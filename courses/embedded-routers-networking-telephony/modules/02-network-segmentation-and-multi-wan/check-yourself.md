# Check Yourself — Module 02

Answer each question in your own words before opening the answer.

---

### Question 1
What does a "one-way door" (`lan → iot`) firewall rule allow, and how does Linux know to let reply packets back into `lan`?

<details>
<summary>Show answer</summary>

It allows devices on `lan` to initiate new connections to `iot`, while blocking `iot` from initiating new connections to `lan`. Linux's stateful connection tracker (`ct state established,related`) remembers the open connection and allows matching reply packets back through.

</details>

---

### Question 2
When Fibre internet recovers after an LTE failover, why can an active VPN or SIP phone stay stuck on LTE unless you take extra action?

<details>
<summary>Show answer</summary>

Linux's NAT connection-tracking table (`nf_conntrack`) keeps the existing flow pinned to the LTE interface's NAT mapping as long as packets keep flowing. Flushing stale conntrack entries on failback forces the flow to re-establish over the restored metric-10 Fibre route.

</details>

---

### Question 3
Why does strict Reverse Path Filtering (`rp_filter=1`) break dual-WAN routers, and what setting fixes it?

<details>
<summary>Show answer</summary>

Strict `rp_filter=1` drops any packet arriving on an interface that is not the current best route back to the sender. When Fibre (`metric 10`) is active, valid packets arriving on the backup LTE interface (`metric 20`) are silently dropped. Switching to loose mode (`rp_filter=2`) fixes this.

</details>

---

### Question 4
Why should a cellular router refuse non-emergency outgoing voice calls when Fibre is down and the house is running on LTE backup?

<details>
<summary>Show answer</summary>

On networks without VoLTE, placing a cellular voice call triggers Circuit-Switched Fallback (CSFB), dropping the modem from 4G LTE down to 3G/2G and interrupting the entire household's backup internet connection. Emergency calls are still allowed, while routine calls are deferred.

</details>
