# NetSage AI - Few-Shot Prompting Examples

## Example 1: Inter-VLAN Sub-Interface Down
### Input:
- Symptom: PC1 cannot reach Server1 in VLAN 30
- Topology: PC1 on Fa0/1 (VLAN 10); Gateway on Router Sub-interface Gi0/0.10
- Show Outputs: GigabitEthernet0/0.10 is administratively down line protocol is down
- Deterministic Results: INTERFACE_ADMIN_DOWN detected on GigabitEthernet0/0.10

### Expected Output:
```json
{
  "root_cause": "Router sub-interface GigabitEthernet0/0.10 is administratively down",
  "osi_layer": "Layer 3",
  "confidence": 0.98,
  "evidence": [
    "GigabitEthernet0/0.10 is administratively down line protocol is down"
  ],
  "alternative_hypotheses": [
    {
      "cause": "Physical link failure on main interface Gi0/0",
      "confidence": 0.15,
      "reason": "Main physical interface might be down, causing all sub-interfaces to go down."
    }
  ],
  "next_command": "show interface GigabitEthernet0/0",
  "next_command_reason": "Verify whether the physical parent interface Gi0/0 is UP before enabling the sub-interface.",
  "fix_steps": [
    "interface GigabitEthernet0/0.10",
    "no shutdown"
  ],
  "verification_command": "show ip interface brief GigabitEthernet0/0.10",
  "uncertainties": [
    "Status of physical interface Gi0/0 is not fully shown."
  ]
}
```

## Example 2: DHCP Scope Pool Exhaustion
### Input:
- Symptom: PC2 assigned 169.254.x.x APIPA address
- Topology: PC2 connected to Switch SW1 Port Fa0/2; DHCP Server located on Router R1
- Show Outputs: ip dhcp pool LAN_POOL; total addresses 10; leased 10; zero available
- Deterministic Results: DHCP_POOL_EXHAUSTED detected on pool LAN_POOL

### Expected Output:
```json
{
  "root_cause": "DHCP Scope Pool Exhaustion on pool LAN_POOL",
  "osi_layer": "Layer 7",
  "confidence": 0.95,
  "evidence": [
    "ip dhcp pool LAN_POOL; total addresses 10; leased 10; zero available"
  ],
  "alternative_hypotheses": [
    {
      "cause": "DHCP Relay or IP Helper failure",
      "confidence": 0.10,
      "reason": "Relay could fail if DHCP discover packets are dropped before reaching router."
    }
  ],
  "next_command": "show ip dhcp binding",
  "next_command_reason": "Inspect active DHCP leases to identify unauthorized or stale client IP assignments.",
  "fix_steps": [
    "ip dhcp pool LAN_POOL",
    "network 192.168.1.0 255.255.255.0",
    "clear ip dhcp binding *"
  ],
  "verification_command": "show ip dhcp pool LAN_POOL",
  "uncertainties": [
    "Whether lease duration is excessively long or subnet size is too small."
  ]
}
```
