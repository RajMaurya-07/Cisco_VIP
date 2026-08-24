import pytest
from src.checker import run_all_checks

def test_interface_admin_down_check():
    case_data = {
        "symptom": "PC1 cannot reach server",
        "topology_note": "PC1 on Fa0/1",
        "show_outputs": "GigabitEthernet0/0.10 is administratively down line protocol is down"
    }
    results = run_all_checks(case_data)
    rule_ids = [r["rule_id"] for r in results]
    assert "INTERFACE_ADMIN_DOWN" in rule_ids
    assert results[0]["status"] == "ERROR_DETECTED"

def test_dhcp_pool_exhaustion_check():
    case_data = {
        "symptom": "APIPA address assigned",
        "topology_note": "SW1 Port Fa0/2",
        "show_outputs": "ip dhcp pool LAN_POOL; total addresses 10; leased 10; zero available"
    }
    results = run_all_checks(case_data)
    rule_ids = [r["rule_id"] for r in results]
    assert "DHCP_POOL_EXHAUSTED" in rule_ids

def test_ospf_timer_mismatch_check():
    case_data = {
        "symptom": "OSPF adjacency fail",
        "topology_note": "R1 to R2 link",
        "show_outputs": "R1: ip ospf hello-interval 10; R2: ip ospf hello-interval 20 mismatch"
    }
    results = run_all_checks(case_data)
    rule_ids = [r["rule_id"] for r in results]
    assert "OSPF_TIMER_MISMATCH" in rule_ids

def test_acl_deny_check():
    case_data = {
        "symptom": "HTTP port 80 unreachable",
        "topology_note": "Sales subnet to Web server",
        "show_outputs": "access-list 101 deny tcp 192.168.10.0 0.0.0.255 host 10.0.0.10 eq 80"
    }
    results = run_all_checks(case_data)
    rule_ids = [r["rule_id"] for r in results]
    assert "ACL_DENY_DETECTED" in rule_ids

def test_vlan_trunk_pruned_check():
    case_data = {
        "symptom": "VLAN 20 traffic failing",
        "topology_note": "Trunk link SW1 to SW2",
        "show_outputs": "Switchport trunk allowed vlan 10 30 40 (VLAN 20 missing from allowed list)"
    }
    results = run_all_checks(case_data)
    rule_ids = [r["rule_id"] for r in results]
    assert "VLAN_TRUNK_PRUNED" in rule_ids
