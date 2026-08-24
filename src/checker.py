import re
from typing import List, Dict, Any

class RuleCheckResult:
    """Represents the result of a single deterministic rule check."""
    def __init__(self, rule_id: str, status: str, severity: str, evidence: str, explanation: str):
        self.rule_id = rule_id
        self.status = status  # ERROR_DETECTED, WARNING, PASS, INSUFFICIENT_EVIDENCE
        self.severity = severity  # HIGH, MEDIUM, LOW
        self.evidence = evidence
        self.explanation = explanation

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "status": self.status,
            "severity": self.severity,
            "evidence": self.evidence,
            "explanation": self.explanation
        }

def run_all_checks(case_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Runs all deterministic rules against a case dictionary containing show_outputs, topology_note, and symptom.
    Returns a list of check result dictionaries.
    """
    show_output = case_data.get("show_outputs", "")
    topology = case_data.get("topology_note", "")
    symptom = case_data.get("symptom", "")
    combined_text = f"{symptom} | {topology} | {show_output}"

    results = []

    # Rule 1: Interface Admin Down / Shutdown
    if re.search(r"administratively down", combined_text, re.IGNORECASE) or (re.search(r"\bshutdown\b", combined_text, re.IGNORECASE) and not re.search(r"no shutdown", combined_text, re.IGNORECASE)):
        match = re.search(r"([A-Za-z0-9/\.]+ is administratively down)|(interface [A-Za-z0-9/\.]+.*shutdown)", combined_text, re.IGNORECASE)
        ev = match.group(0) if match else "Interface in shutdown state"
        results.append(RuleCheckResult(
            rule_id="INTERFACE_ADMIN_DOWN",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence=ev,
            explanation="The interface is administratively down (shutdown). Traffic cannot flow until 'no shutdown' is configured."
        ).to_dict())

    # Rule 2: DHCP Scope Pool Exhaustion
    if re.search(r"leased 10; zero available|pool exhaustion|leases exhausted", combined_text, re.IGNORECASE) or ("leased" in combined_text.lower() and "zero available" in combined_text.lower()):
        results.append(RuleCheckResult(
            rule_id="DHCP_POOL_EXHAUSTED",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="total addresses 10; leased 10; zero available",
            explanation="DHCP address pool has reached maximum capacity. Clients will fail to receive IP leases or get APIPA addresses."
        ).to_dict())

    # Rule 3: DNS Service Disabled / Inactive
    if re.search(r"no ip domain-lookup|dns service disabled|name-server.*not active", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="DNS_DISABLED",
            status="ERROR_DETECTED",
            severity="MEDIUM",
            evidence="no ip domain-lookup or inactive name-server",
            explanation="DNS resolution is disabled or DNS server IP is unreachable/inactive."
        ).to_dict())

    # Rule 4: OSPF Hello / Dead Timer Mismatch
    if re.search(r"hello-interval", combined_text, re.IGNORECASE) and ("mismatch" in combined_text.lower() or re.search(r"R1.*hello-interval 10.*R2.*hello-interval 20", combined_text, re.IGNORECASE)):
        results.append(RuleCheckResult(
            rule_id="OSPF_TIMER_MISMATCH",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="OSPF Hello Interval mismatch detected between OSPF neighbors",
            explanation="OSPF neighbors must have matching Hello and Dead timers to form an adjacency."
        ).to_dict())

    # Rule 5: ACL Blocking Specific Port / Traffic
    if re.search(r"access-list \d+ deny|deny tcp|deny ip|ACL blocking", combined_text, re.IGNORECASE):
        match = re.search(r"access-list \d+ deny[^\,\;]*|deny (tcp|udp|ip)[^\,\;]*", combined_text, re.IGNORECASE)
        ev = match.group(0) if match else "ACL deny statement active"
        results.append(RuleCheckResult(
            rule_id="ACL_DENY_DETECTED",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence=ev,
            explanation="An Access Control List (ACL) rule explicitly blocks required traffic."
        ).to_dict())

    # Rule 6: Missing ACL Rules for Required Ports (FTP, HTTPS, Guest)
    if re.search(r"missing port 21|missing port 443|overly permissive", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="ACL_MISCONFIGURATION",
            status="ERROR_DETECTED",
            severity="MEDIUM",
            evidence="ACL configuration incomplete or missing required port permission/restriction",
            explanation="The ACL does not permit essential port traffic (e.g. FTP control port 21 or HTTPS port 443) or is overly broad."
        ).to_dict())

    # Rule 7: NAT Overload / Direction Missing
    if re.search(r"missing overload keyword|missing ip nat inside|nat interface direction missing", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="NAT_MISCONFIGURATION",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="NAT configuration error (missing overload or missing ip nat inside/outside designation)",
            explanation="Network Address Translation fails because overload keyword or sub-interface direction is omitted."
        ).to_dict())

    # Rule 8: VLAN Missing / Pruned from Trunk
    if re.search(r"vlan.*missing from allowed list|vlan pruned|allowed vlan", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="VLAN_TRUNK_PRUNED",
            status="ERROR_DETECTED",
            severity="MEDIUM",
            evidence="VLAN missing from switchport trunk allowed vlan list",
            explanation="The target VLAN is not permitted across the trunk link."
        ).to_dict())

    # Rule 9: Switchport Mode Access instead of Trunk
    if re.search(r"switchport mode access|inter-switch link configured as access", combined_text, re.IGNORECASE) and ("across switch" in combined_text.lower() or "vlan" in combined_text.lower() or "SW1" in combined_text):
        results.append(RuleCheckResult(
            rule_id="TRUNK_MODE_MISMATCH",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="Inter-switch link configured with 'switchport mode access' instead of 'trunk'",
            explanation="Trunking must be configured on inter-switch connections to pass multi-VLAN traffic."
        ).to_dict())

    # Rule 10: Default Gateway / Subnet Boundary Misconfiguration
    if re.search(r"gateway set to|default gateway|outside client subnet|outside subnet boundary", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="GATEWAY_MISCONFIGURATION",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="Default Gateway misconfigured or outside valid client subnet boundary",
            explanation="Host cannot route traffic beyond its local network because the default gateway IP is invalid or unreachable."
        ).to_dict())

    # Rule 11: OSPF Passive Interface Enabled on Active Link
    if re.search(r"passive-interface", combined_text, re.IGNORECASE) and re.search(r"Serial|Gigabit|FastEthernet|active OSPF link", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="OSPF_PASSIVE_INTERFACE",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="passive-interface enabled on neighbor-facing interface",
            explanation="OSPF Hello packets are suppressed on passive interfaces, preventing neighbor relationship formation."
        ).to_dict())

    # Rule 12: Missing IP Helper Address for DHCP
    if re.search(r"missing ip helper-address|dhcp relay failing", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="DHCP_HELPER_MISSING",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="Missing 'ip helper-address' on router interface servicing remote DHCP clients",
            explanation="Routers drop broadcast DHCP Discovers unless 'ip helper-address <DHCP_SERVER_IP>' is configured."
        ).to_dict())

    # Rule 13: Invalid Static Route Next-Hop IP
    if re.search(r"next-hop ip.*unreachable|invalid static route", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="STATIC_ROUTE_NEXT_HOP_INVALID",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="Static route next-hop IP is unreachable or outside local interface subnet",
            explanation="Static route cannot be installed in the routing table if the next-hop IP address is not recursively resolvable."
        ).to_dict())

    # Rule 14: RADIUS Shared Secret Mismatch
    if re.search(r"incorrect_secret_key|radius.*secret|radius shared secret mismatch", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="RADIUS_SECRET_MISMATCH",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="radius-server key mismatch configured on WLC or Authenticator",
            explanation="Wireless enterprise authentication fails when WLC and RADIUS server pre-shared keys differ."
        ).to_dict())

    # Rule 15: Native VLAN Mismatch
    if re.search(r"native vlan mismatch|native vlan 10.*native vlan 99", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="NATIVE_VLAN_MISMATCH",
            status="WARNING",
            severity="LOW",
            evidence="Native VLAN numbers differ on connected trunk interfaces",
            explanation="Native VLAN mismatch causes CDP warnings and potential VLAN hopping/traffic leakage."
        ).to_dict())

    # Rule 16: OSPF Redistribution Missing Subnets Flag
    if re.search(r"missing subnets keyword|redistribute eigrp.*missing subnets", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="OSPF_REDISTRIBUTE_NO_SUBNETS",
            status="ERROR_DETECTED",
            severity="MEDIUM",
            evidence="'redistribute' command missing 'subnets' keyword",
            explanation="Without the 'subnets' keyword, OSPF only redistributes classful networks, dropping subnetted routes."
        ).to_dict())

    # Rule 17: Duplicate IP Address Conflict
    if re.search(r"duplicate address|DUP_ADDR", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="DUPLICATE_IP_ADDRESS",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="%IP-4-DUP_ADDR duplicate IP log entry detected",
            explanation="Two or more devices on the same broadcast domain share the same IP address, causing intermittent connectivity."
        ).to_dict())

    # Rule 18: VTP Domain Name Mismatch
    if re.search(r"vtp domain.*mismatch|case sensitive mismatch", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="VTP_DOMAIN_MISMATCH",
            status="ERROR_DETECTED",
            severity="MEDIUM",
            evidence="VTP domain name mismatch (case-sensitive check failed)",
            explanation="Switches with different VTP domain names will not synchronize VLAN databases."
        ).to_dict())

    # Rule 19: Dynamic ARP Inspection (DAI) Untrusted Uplink
    if re.search(r"arp inspection trust missing|uplink trunk port not configured as dai trusted", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="DAI_UNTRUSTED_UPLINK",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="Uplink interface missing 'ip arp inspection trust'",
            explanation="DAI drops legitimate ARP packets passing through non-trusted uplink ports."
        ).to_dict())

    # Rule 20: Port Security Violation
    if re.search(r"PORT_SECURITY-2-PSECURE_VIOLATION|port security violation", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="PORT_SECURITY_VIOLATION",
            status="ERROR_DETECTED",
            severity="MEDIUM",
            evidence="%PORT_SECURITY-2-PSECURE_VIOLATION detected on access port",
            explanation="Unrecognized MAC address connected or maximum MAC count exceeded, causing port shutdown/err-disable."
        ).to_dict())

    # Rule 21: HSRP Timer Mismatch
    if re.search(r"hsrp timer mismatch|standby 1 priority.*hello 3.*hello 10", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="HSRP_TIMER_MISMATCH",
            status="ERROR_DETECTED",
            severity="MEDIUM",
            evidence="HSRP Hello/Hold timers do not match between Active and Standby routers",
            explanation="HSRP peers with mismatched timers can cause flap conditions and dual-active split-brain behavior."
        ).to_dict())

    # Rule 22: Router Sub-interface Missing 802.1Q Encapsulation
    if re.search(r"missing encapsulation dot1Q|encapsulation missing", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="DOT1Q_ENCAPSULATION_MISSING",
            status="ERROR_DETECTED",
            severity="HIGH",
            evidence="Sub-interface missing 'encapsulation dot1Q <vlan-id>' command",
            explanation="Router sub-interface cannot process VLAN-tagged frames without explicit 802.1Q encapsulation mapping."
        ).to_dict())

    # Rule 23: IPv6 Router Advertisements Suppressed
    if re.search(r"ipv6 nd suppress-ra|ra suppressed", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="IPV6_RA_SUPPRESSED",
            status="ERROR_DETECTED",
            severity="MEDIUM",
            evidence="ipv6 nd suppress-ra active on interface",
            explanation="Suppressing Router Advertisements prevents IPv6 hosts from discovering prefix information via SLAAC."
        ).to_dict())

    # Rule 24: CDP Disabled Globally
    if re.search(r"no cdp run|cdp disabled globally", combined_text, re.IGNORECASE):
        results.append(RuleCheckResult(
            rule_id="CDP_DISABLED_GLOBALLY",
            status="WARNING",
            severity="LOW",
            evidence="no cdp run in device global configuration",
            explanation="Cisco Discovery Protocol is disabled globally, preventing neighbor discovery and IP phone VLAN auto-discovery."
        ).to_dict())

    # Fallback check if no errors were matched
    if not results:
        results.append(RuleCheckResult(
            rule_id="GENERAL_INSPECTION",
            status="INSUFFICIENT_EVIDENCE",
            severity="LOW",
            evidence=show_output[:100] + ("..." if len(show_output) > 100 else ""),
            explanation="No deterministic rule flagged an explicit syntax pattern. Contextual LLM reasoning is required."
        ).to_dict())

    return results
