# Zabbix | distinguish saturation, link loss and stale data

Collect a single Linux interface every 60 seconds and derive several metrics from one JSON sample. Use a physical full-duplex interface with a known line rate. Linux virtual links may report unknown operational state, which this collector treats as down.

## Agent and master item

Run `python3 check.py` to replay synthetic counters. For live sampling try `python3 collector.py eth0 1000` using the actual interface and speed in Mbps. Install the script as a root-owned read-only file under /opt/lab and adapt the fixed UserParameter in agent.conf.example. Test as the agent user before reloading the agent.

Create a host named BranchLab and a Zabbix agent master text item keyed lab.net.raw with a 60s interval. Use the existing authenticated agent connection. Create the following numeric dependent items using lab.net.raw as master. Apply steps left to right.

| Key | JSONPath | Further preprocessing | Type |
|---|---|---|---|
| lab.up | $.up | none | unsigned |
| lab.rx | $.rx_bytes | Change per second then multiply by 8 | float bps |
| lab.tx | $.tx_bytes | Change per second then multiply by 8 | float bps |
| lab.rxerr | $.rx_errors | Change per second | float |
| lab.txerr | $.tx_errors | Change per second | float |
| lab.capacity | $.capacity | none | unsigned bps |

## Trigger expressions

Create a stale-data trigger with `nodata(/BranchLab/lab.net.raw,5m)=1`. Make link loss dependent on stale data and capacity alerts dependent on both. Link loss uses `max(/BranchLab/lab.up,#3)=0`.

For inbound saturation use the following problem and recovery expressions. Repeat with lab.tx for outbound saturation.

```text
min(/BranchLab/lab.rx,5m)>0.85*last(/BranchLab/lab.capacity) and count(/BranchLab/lab.rx,5m)>=5 and last(/BranchLab/lab.up)=1
max(/BranchLab/lab.rx,5m)<0.70*last(/BranchLab/lab.capacity)
```

The two thresholds prevent repeated alerts near 85%. Compare directions independently because the link is full duplex. Inspect errors before assuming congestion. A counter reset or speed change invalidates a baseline. The offline rates function discards that interval. Live preprocessing runs independently per item, so review history after resets and suppress alerts during speed changes.

## Acceptance drill

On a disposable host observe a baseline plus five complete intervals. Verify the first rate needs two samples. Stop the lab collector and expect stale data after five minutes. Restore it and check timestamps before closing the alert. The offline fixture validates arithmetic only. Configure and test triggers in your own Zabbix instance.

## Interpret a sample

A 6,750,000,000-byte increase in 60 seconds equals 900,000,000 bits per second. On a 1,000 Mbps full-duplex link that direction is at 90%. An 800 Mbps return stream makes the peak directional load 90%, not 170%.

The collector now includes the kernel interface index (ifindex). The offline comparison returns no rate if the index changes, even when the interface name is reused. The master JSON includes this field automatically. To track it in Zabbix add an unsigned dependent item lab.ifindex with JSONPath `$.ifindex`. Review index changes before interpreting spikes.

The host must expose /sys/class/net, including ifindex and the statistics files. Restricted containers may omit this mount. In that case the collector exits with an error instead of sending a zero reading.
