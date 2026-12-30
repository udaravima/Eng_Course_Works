# Follow the signal

```text
provider terminal → shared fiber → splitter → home optical terminal
                                                      ↓
                                                   gateway
                                                ↙          ↘
                                      wired socket        Wi-Fi point
```

One box may contain the last three parts. A single light on the box rarely describes all three.

| Observation | What it tells you | What still needs a check |
|---|---|---|
| Received power in dBm | How much light arrived | Whether the terminal joined |
| O5 | The optical link reached its working state | The service assigned to a socket |
| Service rule | Where traffic should go | Whether data gets through |
| Wi-Fi connection | The laptop joined a point | Whether the gateway can reach the internet |

> **[Grad / Honors Extension]** Read [the GPON transmission standard](https://www.itu.int/rec/T-REC-G.984.3/en) for timing, [the optical management standard](https://www.itu.int/rec/T-REC-G.988/en) for service rules and [the Broadband Forum models](https://cwmp-data-models.broadband-forum.org/) for settings. The exercises simplify these systems.
