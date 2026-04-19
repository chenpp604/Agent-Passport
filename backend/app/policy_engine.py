from pathlib import Path
from typing import Any

import yaml


class PolicyEngine:
    def __init__(self, policy_file: str):
        self.policy_file = policy_file
        self.default_effect = "deny"
        self.policies: list[dict[str, Any]] = []
        self.load()

    def load(self) -> None:
        file_path = Path(self.policy_file)
        if not file_path.exists():
            raise FileNotFoundError(f"Policy file not found: {self.policy_file}")
        content = yaml.safe_load(file_path.read_text(encoding="utf-8"))
        self.default_effect = content.get("default_effect", "deny")
        self.policies = sorted(content.get("policies", []), key=lambda p: p.get("priority", 1000))

    def evaluate(self, claims: dict, action: str, resource: dict, context: dict) -> tuple[str, str, str]:
        for policy in self.policies:
            if not self._match_subject(policy.get("subject", {}), claims):
                continue
            if not self._match_action(policy.get("action", []), action):
                continue
            if not self._match_resource(policy.get("resource", {}), resource, claims):
                continue
            if not self._match_condition(policy.get("condition", {}), context, claims):
                continue
            return policy["effect"], f"matched_{policy['policy_id']}", policy["policy_id"]
        return self.default_effect, "no_policy_matched", "DEFAULT_DENY"

    @staticmethod
    def _match_action(policy_actions: list[str], action: str) -> bool:
        return "*" in policy_actions or action in policy_actions

    @staticmethod
    def _match_subject(subject_rule: dict, claims: dict) -> bool:
        role = claims.get("role")
        status = claims.get("status")
        if "role_in" in subject_rule and role not in subject_rule["role_in"]:
            return False
        if "status_eq" in subject_rule and status != subject_rule["status_eq"]:
            return False
        if "status_in" in subject_rule and status not in subject_rule["status_in"]:
            return False
        return True

    @staticmethod
    def _match_resource(resource_rule: dict, resource: dict, claims: dict) -> bool:
        if resource_rule.get("any"):
            return True
        if "classification_in" in resource_rule:
            if resource.get("classification") not in resource_rule["classification_in"]:
                return False
        if "domain_in" in resource_rule:
            if resource.get("domain") not in resource_rule["domain_in"]:
                return False
        if "tool_in" in resource_rule:
            if resource.get("tool") not in resource_rule["tool_in"]:
                return False
        if "contains_sensitive_fields" in resource_rule:
            if resource.get("contains_sensitive_fields") != resource_rule["contains_sensitive_fields"]:
                return False
        if "domain_not_in_claim" in resource_rule:
            claim_key = resource_rule["domain_not_in_claim"]
            if resource.get("domain") in claims.get(claim_key, []):
                return False
        return True

    @staticmethod
    def _match_condition(condition_rule: dict, context: dict, claims: dict) -> bool:
        if not condition_rule:
            return True
        if "risk_level_in" in condition_rule and claims.get("risk_level") not in condition_rule["risk_level_in"]:
            return False
        if "approval_flag_eq" in condition_rule and context.get("approval_flag") != condition_rule["approval_flag_eq"]:
            return False
        if "masking_enabled_eq" in condition_rule and context.get("masking_enabled") != condition_rule["masking_enabled_eq"]:
            return False
        if "tool_in_claim" in condition_rule:
            claim_key = condition_rule["tool_in_claim"]
            tool = context.get("tool")
            if tool not in claims.get(claim_key, []):
                return False
        if "passport_valid_eq" in condition_rule and context.get("passport_valid") != condition_rule["passport_valid_eq"]:
            return False
        return True
