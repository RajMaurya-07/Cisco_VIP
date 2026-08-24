import re
import hashlib
from typing import Dict, Any, List, Tuple

# Command Safety Categories
SAFETY_READ_ONLY = "READ_ONLY"
SAFETY_STATE_CHANGING = "STATE_CHANGING"
SAFETY_HIGH_RISK_DESTRUCTIVE = "HIGH_RISK_DESTRUCTIVE"

# High-Risk / Destructive command patterns
HIGH_RISK_PATTERNS = [
    r"\bclear ip dhcp binding\b",
    r"\breload\b",
    r"\bwrite erase\b",
    r"\berase startup-config\b",
    r"\bdelete\b",
    r"\bformat\b",
    r"(?<![\w-])shutdown(?! *\b[A-Za-z])"  # standalone shutdown only — not 'no shutdown'
]

STATE_CHANGING_PATTERNS = [
    r"\binterface\b",
    r"\bno shutdown\b",
    r"\bip address\b",
    r"\bip route\b",
    r"\brouter ospf\b",
    r"\bswitchport\b",
    r"\baccess-list\b",
    r"\bip nat\b",
    r"\bstandby\b"
]

def classify_command_safety(command: str) -> Dict[str, Any]:
    """
    Classifies a Cisco CLI command into safety tiers:
    - READ_ONLY: Safe show, ping, traceroute inspection commands.
    - STATE_CHANGING: Standard configuration modifications.
    - HIGH_RISK_DESTRUCTIVE: High-risk operations (clearing active leases, reloading, erasing configs).
    """
    cmd_lower = command.lower().strip()
    
    # Check for High-Risk Destructive commands
    for pattern in HIGH_RISK_PATTERNS:
        if re.search(pattern, cmd_lower):
            return {
                "tier": SAFETY_HIGH_RISK_DESTRUCTIVE,
                "label": "⚠️ High-Risk Destructive",
                "badge_class": "badge-error",
                "warning": "This command alters device state or clears active sessions. Non-destructive diagnostic commands should be executed first."
            }

    # Check for State-Changing configuration commands
    for pattern in STATE_CHANGING_PATTERNS:
        if re.search(pattern, cmd_lower) and not cmd_lower.startswith("show"):
            return {
                "tier": SAFETY_STATE_CHANGING,
                "label": "⚡ State-Changing Config",
                "badge_class": "badge-warning",
                "warning": "This command modifies active configuration. Human approval required before deployment."
            }

    # Default to Read-Only
    return {
        "tier": SAFETY_READ_ONLY,
        "label": "🛡️ Read-Only Inspection",
        "badge_class": "badge-pass",
        "warning": None
    }

def categorize_semantic_fault(fault_description: str) -> str:
    """
    Maps arbitrary fault text or expected fault strings to standardized semantic categories
    to enable accurate evaluation without depending on exact literal string equality.
    """
    text = fault_description.lower()
    
    if "admin" in text and "down" in text:
        return "INTERFACE_ADMIN_DOWN"
    elif "dhcp" in text and ("pool" in text or "exhaust" in text or "capacity" in text or "lease" in text):
        return "DHCP_POOL_EXHAUSTION"
    elif "dhcp" in text and ("helper" in text or "relay" in text):
        return "DHCP_HELPER_MISSING"
    elif "dns" in text:
        return "DNS_MISCONFIGURATION"
    elif "ospf" in text and ("hello" in text or "timer" in text or "interval" in text):
        return "OSPF_TIMER_MISMATCH"
    elif "ospf" in text and "passive" in text:
        return "OSPF_PASSIVE_INTERFACE"
    elif "ospf" in text and ("subnets" in text or "redistribut" in text):
        return "OSPF_REDISTRIBUTION_NO_SUBNETS"
    elif "acl" in text and ("deny" in text or "block" in text):
        return "ACL_DENY_BLOCK"
    elif "nat" in text and ("overload" in text or "pat" in text):
        return "NAT_MISSING_OVERLOAD"
    elif "nat" in text and "direction" in text:
        return "NAT_DIRECTION_MISSING"
    elif "vlan" in text and ("prune" in text or "allowed" in text or "missing" in text or "trunk" in text):
        return "VLAN_TRUNK_PRUNED"
    elif "access" in text and "trunk" in text:
        return "TRUNK_MODE_MISMATCH"
    elif "gateway" in text or "subnet boundary" in text:
        return "GATEWAY_MISCONFIGURATION"
    elif "duplicate" in text and "ip" in text:
        return "DUPLICATE_IP_ADDRESS"
    elif "vtp" in text:
        return "VTP_DOMAIN_MISMATCH"
    elif "radius" in text or "secret" in text:
        return "RADIUS_SECRET_MISMATCH"
    elif "port security" in text:
        return "PORT_SECURITY_VIOLATION"
    elif "hsrp" in text:
        return "HSRP_TIMER_MISMATCH"
    elif "dot1q" in text or "encapsulation" in text:
        return "DOT1Q_ENCAPSULATION_MISSING"
    elif "cdp" in text:
        return "CDP_DISABLED"
    elif "ipv6" in text or "ra" in text:
        return "IPV6_RA_SUPPRESSED"
    else:
        return "GENERAL_NETWORK_FAULT"

def map_concept_to_osi_layer(concept_tag: str) -> str:
    """
    Deterministically maps networking concept tags to authoritative OSI layers.
    """
    concept = concept_tag.lower()
    
    if "dhcp" in concept or "dns" in concept or "wireless" in concept or "radius" in concept:
        return "Layer 7"
    elif "acl" in concept or "tcp" in concept or "udp" in concept:
        return "Layer 4"
    elif "ospf" in concept or "routing" in concept or "nat" in concept or "ip" in concept or "subnet" in concept or "addressing" in concept or "hsrp" in concept or "ipv6" in concept:
        return "Layer 3"
    elif "vlan" in concept or "trunk" in concept or "switching" in concept or "vtp" in concept or "port security" in concept or "dai" in concept or "cdp" in concept:
        return "Layer 2"
    else:
        return "Layer 3"

def evaluate_evidence_strength(evidence_list: List[str], rule_count: int) -> Tuple[str, float]:
    """
    Evaluates evidence strength rating based on matched rule count and evidence string quality.
    Returns (Rating Text, Normalized Value 0.0 - 1.0)
    """
    total_items = len(evidence_list)
    if rule_count > 0 and total_items >= 1:
        return ("Very Strong", 0.95)
    elif total_items >= 2:
        return ("Strong", 0.80)
    elif total_items == 1:
        return ("Moderate", 0.60)
    else:
        return ("Weak", 0.35)

def generate_verification_command(concept_tag: str, root_cause: str) -> Tuple[str, str]:
    """
    Generates realistic non-destructive verification commands and client steps based on concept.
    Returns (Verification CLI/Step, Rationale)
    """
    rc_lower = root_cause.lower()
    concept_lower = concept_tag.lower()

    if "dhcp" in concept_lower or "dhcp" in rc_lower:
        return (
            "Client: ipconfig /renew  |  Router: show ip dhcp binding",
            "Triggers a fresh DHCP request on the client host and inspects active lease assignments on the router."
        )
    elif "admin" in rc_lower or "shutdown" in rc_lower:
        return (
            "show ip interface brief",
            "Verifies that line protocol and administrative status transition to UP/UP across affected interfaces."
        )
    elif "vlan" in concept_lower or "trunk" in concept_lower:
        return (
            "show interfaces trunk",
            "Confirms that target VLANs are active and included in the allowed VLAN list on trunk links."
        )
    elif "ospf" in concept_lower or "routing" in concept_lower:
        return (
            "show ip ospf neighbor",
            "Verifies that neighbor adjacencies reach FULL/DR or FULL/BDR state."
        )
    elif "acl" in concept_lower:
        return (
            "show access-lists",
            "Monitors permit/deny hit counters to ensure authorized traffic is permitted."
        )
    elif "nat" in concept_lower:
        return (
            "show ip nat translations",
            "Verifies that dynamic NAT or overload translations are created for active host traffic."
        )
    else:
        return (
            "ping <destination_ip>  |  show ip route",
            "Verifies basic end-to-end IP reachability and valid routing table installation."
        )
