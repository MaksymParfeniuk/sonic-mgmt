
# FIB test

### Test execution
For example i use test_basic_fib`

The `test_basic_fib` test is parameterized using `pytest.mark.parametrize`:

```
@pytest.mark.parametrize("ipv4, ipv6, mtu", [
    pytest.param(True, True, 1514)
])
```
These parameters define whether IPv4 and IPv6 forwarding are tested and specify the test packet MTU (1514 bytes)

The `test_basic_fib` function acts as a wrapper that prepares the required information and starts the actual PTF test using `ptf_runner()`.

The execution flow:
1. Pytest initializes the required fixtures and provides testbed information and DUT configuration facts.
2. `fib_info_files_per_function()` collects FIB information from the DUT and generates FIB files on the PTF host.
3. `ptf_test_port_map_active_active()` generates the mapping between PTF ports and DUT interfaces.
4. `ptf_runner()` starts `fib_test.FibTest` on the PTF host and passes the generated FIB files, port mapping, and test parameters.
5. `FibTest` sends packets and verifies that they arrive on the expected PTF ports.

Fixtures used in test:
|Fixture|Purpose|

`duthosts` - Provides access to DUT devices.
`ptfhost` - Provides access to the PTF host.
`tbinfo` - Provides testbed and topology information.
`duts_running_config_facts` - Provides facts collected from the current DUT configuration.
`duts_minigraph_facts` - Provides topology and interface information from Minigraph.
`updated_tbinfo` - Provides updated testbed information when required.
`ignore_ttl` - Controls whether TTL is ignored during packet verification.
`single_fib_for_duts` - Controls FIB file handling for multiple DUTs.
`request` - Provides information about the current pytest test execution.

Run command:
`sudo ./run_tests.sh -n ntn-ch3-t1 -d ntn01-cae-8201-3 -t t1,any -e --disable_loganalyzer -u -c fib/test_fib.py`

Result:
```
collected 16 items

fib/test_fib.py::test_basic_fib[True-True-1514] PASSED [ 6%]
fib/test_fib.py::test_hash[ipv4] PASSED [ 12%]
fib/test_fib.py::test_hash[ipv6] PASSED [ 18%]
fib/test_fib.py::test_ipinip_hash[ipv4] PASSED [ 25%]
fib/test_fib.py::test_ipinip_hash[ipv6] PASSED [ 31%]
fib/test_fib.py::test_ipinip_hash_negative[ipv4] PASSED [ 37%]
fib/test_fib.py::test_ipinip_hash_negative[ipv6] PASSED [ 43%]
fib/test_fib.py::test_vxlan_hash[ipv4-ipv4] PASSED [ 50%]
fib/test_fib.py::test_vxlan_hash[ipv4-ipv6] PASSED [ 56%]
fib/test_fib.py::test_vxlan_hash[ipv6-ipv6] PASSED [ 62%]
fib/test_fib.py::test_vxlan_hash[ipv6-ipv4] PASSED [ 68%]
fib/test_fib.py::test_nvgre_hash[ipv4-ipv4] PASSED [ 75%]
fib/test_fib.py::test_nvgre_hash[ipv4-ipv6] PASSED [ 81%]
fib/test_fib.py::test_nvgre_hash[ipv6-ipv6] PASSED [ 87%]
fib/test_fib.py::test_nvgre_hash[ipv6-ipv4] PASSED [ 93%]
fib/test_fib.py::test_ecmp_group_member_flap[True-False-1514] PASSED [100%]
```
### How test collects fib info.
**Test: `test_basic_fib`**

The test calls `fib_info_files_per_function()` that store FIB info in files on the PTF host.
`fib_info_files_per_function()` calls `collect_fib_info()` that returns ordered FIB snapshots.
`collect_fib_info()` calls `get_fib_info()` that get parsed FIB information from redis DB.
Returns: dict map of prefix to PTF ports that connected to DUT output ports.


### How DUT interfaces are mapped to PTF ports.

To run the test we need port mapping between dut and ptf host
in the `test_basic_fdb` test we call `ptf_test_port_map_active_active()` that generates mapping between PTF ports and DUT interfaces.

It uses testbed topology information (`tbinfo`)
`ptf_dut_intf_map` - maps PTF port indices to DUT indices and DUT port indices. `ptf_map_disabled` - contains information about disabled PTF ports. 
`duts` - contains DUT hostnames.
 `topo.name` - identifies the topology type.
minigraph facts (`duts_minigraph_facts`) and running config facts (`duts_running_config_facts`) to determine which DUT interface corresponds to each PTF port.

The function excludes disabled ports.
Handles DualToR topologies
Support multi-ASIC devices.
Retrieves the required DUT MAC addresses 

The result of mapping saved as a `JSON` file on the PTF host and passed to `fib_test.FibTest` through `ptf_test_port_map` parameter.

### Forwarding path 

Route prefix: `192.168.16.128/25`

Installed next-hop: `10.0.0.37`
DUT egress interface: `Etherent18`
Used `show ip route 192.168.16.128/25` command to obtain it.

Corresponding PTF port: `18`
From `ptf_test_port_map.json` on the PTF host
also it can be taken from `fib_info_dut_test_basic_fib[True-True-1514]_0.txt` file.


**Expected forwarding behavior:**

According to the DUT routing table, packets destined for `192.168.16.128/25` should be forwarded to the next-hop `10.0.0.37` through the DUT egress interface `Ethernet18`.

Based on the `ptf_test_port_map.json` mapping, `Ethernet18` corresponds to PTF port `18`.

Therefore, the expected forwarding path is:

`192.168.16.128/25` -> `10.0.0.37` -> `Ethernet18` -> PTF port `18`.

**Observed test results:**

The `FibTest` log shows that a packet destined for `192.168.16.128` was sent from PTF port `6` and successfully received on PTF port `18`.

**Relevant log output:** from `/tmp/fib_test.FibTest*.log` file on PTF host.

```
650-07:49:06.771 root : INFO : Sent Ether(src=96:cc:ef:b8:30:06, dst=d4:eb:68:a7:78:00)/IP(src=30.0.0.1, dst=192.168.16.128)/TCP(sport=50354, dport=13240) on port 6
651-07:49:06.771 root : INFO : Expect Ether(src=any, dst=any)/IP(src=30.0.0.1, dst=192.168.16.128)/TCP(sport=50354, dport=13240)
652-07:49:06.771 dataplane : WARNING : Dataplane poll with exp_pkt but no port number
653-07:49:06.772 root : INFO : Recieved packet at port 18 and packet is 1514 bytes
654-07:49:06.772 root : INFO : Recieved packet with length of 1514
655-07:49:06.772 root : INFO : Received packet at 18
```

**Comparison:**

The expected output port was PTF port `18`, and the observed output port was also PTF port `18
. Therefore, the observed forwarding behavior matches the expected forwarding path.

The test successfully verified that the DUT forwarded the packet through the expected egress interface.

