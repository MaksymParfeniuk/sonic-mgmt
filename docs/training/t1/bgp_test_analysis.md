
##### Test execution command
Test execution command to run bgp_fact test.
`sudo ./run_tests.sh -n ntn-ch3-t1 -d ntn01-cae-8201-3 -t t1,any -e --disable_loganalyzer -u -c bgp/test_bgp_fact.py`

##### Pytest execution summary
Test result.
```
collected 1 item 
bgp/test_bgpfact.py::test_bgp_facts[ntn01-cae-8201-3-None] PASSED [100%]
```

##### Fixtures
`duthosts` - provides access to all DUT hosts defined in the testbed.
`enum_frontend_dut_hostname` - returns the hostname of each frontend DUT being tested.
`enum_asic_index` - returns the ASIC instance index used to identify a specific ASIC on the DUT.

##### How the test retrieve BGP neighbor information
Test test_bgp_facts checks bgp neighbor using three different source of information

First: `duthost.bgp_facts()`
Retrieves actual BGP information from FRR through the ansible `bgp_facts` module

Second: `duthost.shell('{} STATE_DB HGET "NEIGH_STATE_TABLE|{}" "state"'.format(sonic_db_cmd, k)`
The test uses `sonic-db-cli` to retrieve a bgp neigbor information from `NEIGH_STATE_TABLE` in `STATE_DB`. This information can be updated by `bgpmon`, which retrieves BGP neighbor state from FRR.
Since `bgpmon` updates STATE_DB periodically the test uses `wait_until()` to allow time for the database to reflect the latest BGP state.

Third: Config facts `get_asic_config_facts(duthost, enum_asic_index)`
Retrieves BGP configuration information from CONFIG_DB.
`CONFIG_DB` contains the intended BGP configuration, so test uses it to verify configured neighbor names, remote AS number and local AS configuration.

##### BGP neighbors collected from DUT
Command
`show ip bgp summary`
Output:
```
IPv4 Unicast Summary:
BGP router identifier 10.1.0.32, local AS number 65100 vrf-id 0
BGP table version 16100
RIB entries 12867, using 1646976 bytes of memory
Peers 32, using 770304 KiB of memory
Peer groups 2, using 128 bytes of memory

Neighbor       V    AS      MsgRcvd  MsgSent  TblVer  InQ  OutQ  Up/Down   State/PfxRcd  NeighborName
10.0.0.1       4    65200   5257     5692     16100   0    0     01:28:00  6370          ARISTA01T2
10.0.0.3       4    65200   5250     5692     16100   0    0     01:28:00  6370          ARISTA02T2
10.0.0.5       4    65200   5255     5692     16100   0    0     01:28:00  6370          ARISTA03T2
10.0.0.7       4    65200   5253     5692     16100   0    0     01:27:59  6370          ARISTA04T2
10.0.0.9       4    65200   5249     5692     16100   0    0     01:27:59  6370          ARISTA05T2
10.0.0.11      4    65200   5253     5692     16100   0    0     01:27:59  6370          ARISTA06T2
10.0.0.13      4    65200   5257     5692     16100   0    0     01:27:59  6370          ARISTA07T2
10.0.0.15      4    65200   5256     5692     16100   0    0     01:28:00  6370          ARISTA08T2
10.0.0.17      4    65200   5252     5692     16100   0    0     01:27:59  6370          ARISTA09T2
10.0.0.19      4    65200   5253     5692     16100   0    0     01:27:59  6370          ARISTA10T2
10.0.0.21      4    65200   5254     5692     16100   0    0     01:28:00  6370          ARISTA11T2
10.0.0.23      4    65200   5254     5692     16100   0    0     01:28:00  6370          ARISTA12T2
10.0.0.25      4    65200   5256     5692     16100   0    0     01:28:00  6370          ARISTA13T2
10.0.0.27      4    65200   5246     5692     16100   0    0     01:28:00  6370          ARISTA14T2
10.0.0.29      4    65200   5255     5692     16100   0    0     01:28:00  6370          ARISTA15T2
10.0.0.31      4    65200   5254     5692     16100   0    0     01:28:00  6370          ARISTA16T2
10.0.0.33      4    64001   2073     5692     16100   0    0     01:28:00  4             ARISTA01T0
10.0.0.35      4    64002   2077     5692     16100   0    0     01:28:00  3             ARISTA02T0
10.0.0.37      4    64003   2078     5692     16100   0    0     01:28:00  4             ARISTA03T0
10.0.0.39      4    64004   2064     5692     16100   0    0     01:28:00  3             ARISTA04T0
10.0.0.41      4    64005   2073     5692     16100   0    0     01:28:00  3             ARISTA05T0
10.0.0.43      4    64006   2067     5692     16100   0    0     01:28:00  3             ARISTA06T0
10.0.0.45      4    64007   2077     5692     16100   0    0     01:28:00  3             ARISTA07T0
10.0.0.47      4    64008   2072     5692     16100   0    0     01:28:00  3             ARISTA08T0
10.0.0.49      4    64009   2069     5692     16100   0    0     01:28:00  3             ARISTA09T0
10.0.0.51      4    64010   2070     5692     16100   0    0     01:28:00  3             ARISTA10T0
10.0.0.53      4    64011   2072     5692     16100   0    0     01:28:00  3             ARISTA11T0
10.0.0.55      4    64012   2067     5692     16100   0    0     01:28:00  3             ARISTA12T0
10.0.0.57      4    64013   2067     5692     16100   0    0     01:28:00  3             ARISTA13T0
10.0.0.59      4    64014   2071     5692     16100   0    0     01:28:00  3             ARISTA14T0
10.0.0.61      4    64015   2072     5692     16100   0    0     01:27:59  3             ARISTA15T0
10.0.0.63      4    64016   2072     5692     16100   0    0     01:27:59  3             ARISTA16T0

Total number of neighbors 32
```

###### Investigation of a BGP Session that is not established
To investigate a BGP session that is not in the `Established` state, I would follow these steps using neighbor `10.0.0.37` as an example.

**1. Check BGP session state**
```
show ip bgp summary
show ip bgp neighbors 10.0.0.37
```
These commands show the current BGP session state, received prefixes, and detailed neighbor information.

**2. Check interface status**
```
show interfaces status
show ip interfaces
```
These commands help verify that the interface connected to the neighbor (`Ethernet18`) is operational and has the expected IP configuration.

**Output:**
```
Interface Lanes Speed MTU FEC Alias Vlan Oper Admin Type Asym PFC

----------- ------------------- ------- ----- ----- ---------- ------ ------ ------- --------------- ----------

Ethernet0 2304,2305,2306,2307 100G 9100 rs Ethernet0 routed up up QSFP28 or later off

Ethernet1 2320,2321,2322,2323 100G 9100 rs Ethernet1 routed up up QSFP28 or later off

Ethernet2 2312,2313,2314,2315 100G 9100 rs Ethernet2 routed up up QSFP28 or later off

Ethernet3 2056,2057,2058,2059 100G 9100 rs Ethernet3 routed up up QSFP28 or later off

Ethernet4 1792,1793,1794,1795 100G 9100 rs Ethernet4 routed up up QSFP28 or later off

Ethernet5 2048,2049,2050,2051 100G 9100 rs Ethernet5 routed up up QSFP28 or later off

Ethernet6 2560,2561,2562,2563 100G 9100 rs Ethernet6 routed up up QSFP28 or later off

Ethernet7 2824,2825,2826,2827 100G 9100 rs Ethernet7 routed up up QSFP28 or later off

Ethernet8 2832,2833,2834,2835 100G 9100 rs Ethernet8 routed up up QSFP28 or later off

Ethernet9 2816,2817,2818,2819 100G 9100 rs Ethernet9 routed up up QSFP28 or later off

Ethernet10 2568,2569,2570,2571 100G 9100 rs Ethernet10 routed up up QSFP28 or later off

Ethernet11 2576,2577,2578,2579 100G 9100 rs Ethernet11 routed up up QSFP28 or later off

Ethernet12 1536,1537,1538,1539 100G 9100 rs Ethernet12 routed up up QSFP28 or later off

Ethernet13 1800,1801,1802,1803 100G 9100 rs Ethernet13 routed up up QSFP28 or later off

Ethernet14 1552,1553,1554,1555 100G 9100 rs Ethernet14 routed up up QSFP28 or later off

Ethernet15 1544,1545,1546,1547 100G 9100 rs Ethernet15 routed up up QSFP28 or later off

Ethernet16 1296,1297,1298,1299 100G 9100 rs Ethernet16 routed up up QSFP28 or later off

Ethernet17 1288,1289,1290,1291 100G 9100 rs Ethernet17 routed up up QSFP28 or later off

Ethernet18 1280,1281,1282,1283 100G 9100 rs Ethernet18 routed up up QSFP28 or later off

Ethernet19 1032,1033,1034,1035 100G 9100 rs Ethernet19 routed up up QSFP28 or later off

Ethernet20 264,265,266,267 100G 9100 rs Ethernet20 routed up up QSFP28 or later off

Ethernet21 272,273,274,275 100G 9100 rs Ethernet21 routed up up QSFP28 or later off

Ethernet22 16,17,18,19 100G 9100 rs Ethernet22 routed up up QSFP28 or later off

Ethernet23 0,1,2,3 100G 9100 rs Ethernet23 routed up up QSFP28 or later off

Ethernet24 256,257,258,259 100G 9100 rs Ethernet24 routed up up QSFP28 or later off

Ethernet25 8,9,10,11 100G 9100 rs Ethernet25 routed up up QSFP28 or later off

Ethernet26 1024,1025,1026,1027 100G 9100 rs Ethernet26 routed up up QSFP28 or later off

Ethernet27 768,769,770,771 100G 9100 rs Ethernet27 routed up up QSFP28 or later off

Ethernet28 520,521,522,523 100G 9100 rs Ethernet28 routed up up QSFP28 or later off

Ethernet29 776,777,778,779 100G 9100 rs Ethernet29 routed up up QSFP28 or later off

Ethernet30 512,513,514,515 100G 9100 rs Ethernet30 routed up up QSFP28 or later off

Ethernet31 528,529,530,531 100G 9100 rs Ethernet31 routed up up QSFP28 or later off
```

**3. Check neighbor reachability**
```
ping -c 3 -I 10.0.0.36 10.0.0.37
ip route get 10.0.0.37
```

These commands verify IP connectivity and show which route and interface are used to reach the neighbor.

**4. Verify BGP configuration**
```
show runningconfiguration bgp
```
Check the local and remote AS numbers, neighbor IP address, authentication settings, and whether the neighbor is administratively disabled.

**5. Check system logs**
```
sudo grep -iE '10\.0\.0\.37|bgp|bgpd' /var/log/syslog | tail -100
```
This command helps identify BGP errors, connection failures and other problems.

**6. Verify the neighbor side**
If the issue is not identified, check the corresponding interface, BGP session, configuration, and logs on `ARISTA03T0` (`10.0.0.37`).

##### Test conditions

**1. Verify BGP session state**
`assert v['state'] == 'established'`
- `v` contains BGP neighbor information retrieved from `bgp_facts()`.
- The test verifies that the BGP session is in the `established` state.

PASS: `v['state'] == 'established'`.
FAIL: `v['state'] != 'established'`.

**2. Verify local BGP AS number**
```
if bgp_confed_asn:
    if confed_peer:
        assert v['local AS'] == int(bgp_asn)
    else:
        assert v['local AS'] == int(bgp_confed_asn)
else:
    assert v['local AS'] == bgp_asn
```

- `v['local AS']` contains the local AS number retrieved from `bgp_facts()`.
- `bgp_asn` contains the device's configured BGP ASN retrieved from CONFIG_DB (`DEVICE_METADATA`).
- `bgp_confed_asn` contains the Confederation ASN retrieved from CONFIG_DB.
- `confed_peer` indicates whether the neighbor is a Confederation peer.

The test verifies that the local AS number reported by FRR matches the expected ASN based on the BGP Confederation configuration.

PASS:
- No Confederation configured → Local AS matches `bgp_asn`.
- Confederation configured and neighbor is a Confederation peer → Local AS matches `bgp_asn`.
- Confederation configured and neighbor is not a Confederation peer → Local AS matches `bgp_confed_asn`.
FAIL: The Local AS number does not match the expected ASN in any of the above scenarios

**3. Verify BGP neighbor state in STATE_DB**
`assert wait_until(30, 5, 0, _neigh_get_state_db)`
- Retrieves `state` and `peerType` from `NEIGH_STATE_TABLE` in STATE_DB.
- `expected_peer_type` is determined by comparing the neighbor's local and remote AS numbers.
- Uses `wait_until()` to allow `bgpmon` time to update STATE_DB (up to 30 seconds).

PASS: STATE_DB reports `state == 'Established'` and the expected `peerType` within 30 seconds.
FAIL: STATE_DB does not report the expected state and peer type within 30 seconds.

**4. Verify BGP neighbor name**
`assert v['name'] == bgp_facts['bgp_neighbors'][k]['description']`
- `v['name']` contains the neighbor name configured in CONFIG_DB.
- `description` contains the neighbor description retrieved from `bgp_facts()`.

The test verifies that the configured neighbor name matches the description reported by FRR.

PASS: Both values match.
FAIL: The configured neighbor name differs from the FRR neighbor description.

**5. Verify BGP remote AS number**
`assert int(v['asn'].encode().decode("utf-8")) == bgp_facts['bgp_neighbors'][k]['remote AS']`
- `v['asn']` contains the remote AS number configured in CONFIG_DB.
- `remote AS` contains the remote AS number retrieved from `bgp_facts()`.

The test verifies that the remote AS number reported by FRR matches the configured value in CONFIG_DB.

PASS: Both AS numbers match.
FAIL: The remote AS number differs from the configured value.

