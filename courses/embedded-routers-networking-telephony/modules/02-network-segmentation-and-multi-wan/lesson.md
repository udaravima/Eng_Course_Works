# Module 02: Network Segmentation, Firewalls & Dual-WAN Failover

> **Goal:** Learn how a router isolates untrusted smart devices from trusted computers using firewall zones, keeps voice calls smooth under heavy downloads with traffic shaping, and switches cleanly between Fibre and 4G LTE without getting stuck.

---

## 1. Why a Flat Home Network Is Dangerous

In a default home router, every device—your laptop, your phone, your desk phone, a guest's phone, and a \$10 smart light bulb—sits on one shared network (`192.168.1.0/24`). If that cheap smart bulb has a security flaw, an attacker can reach your laptop, your router's admin page, and your home phone system directly.

The fix is **network segmentation**: splitting one physical router into separate logical networks (**zones**) with a **default-deny firewall** between them.

```mermaid
flowchart LR
    subgraph Zones["Internal Firewall Zones"]
        LAN["Zone: lan (192.168.1.0/24)<br/>Trusted PCs, SIP Phones, Admin"]
        IOT["Zone: iot (192.168.20.0/24)<br/>Smart Devices (Isolated)"]
        GUEST["Zone: guest (192.168.30.0/24)<br/>Visitors (Isolated)"]
    end

    subgraph Router["Router Services"]
        DNS["dnsmasq -> DNS-over-HTTPS"]
        PBX["Asterisk PBX (LAN-only)"]
        ADMIN["SSH Key-Only + Web UI (LAN-only)"]
    end

    subgraph WAN["Zone: wan (Input/Forward: REJECT)"]
        FIBRE["Fibre PPPoE (Metric 10)"]
        LTE["LTE USB NCM (Metric 20)"]
    end

    LAN -->|"Allowed"| Router
    LAN -->|"One-Way Door (lan -> iot)"| IOT
    LAN -->|"Allowed"| WAN
    IOT -->|"DHCP & DNS Only"| DNS
    IOT -->|"Allowed"| WAN
    GUEST -->|"DHCP & DNS Only"| DNS
    GUEST -->|"Fibre Only (Blocked on LTE)"| FIBRE
```

---

## 2. Four Core Firewall & Traffic Controls

1. **Default-Deny Zones (`nftables` / OpenWrt `firewall4`):**
   - Both `iot` and `guest` zones default to `input REJECT` (cannot talk to the router) and `forward REJECT` (cannot talk to other zones).
   - We add only two narrow exceptions to the router: **DHCP** (UDP port 67, to get an IP address) and **DNS** (TCP/UDP port 53, to look up domain names).
2. **One-Way Door (`lan → iot`):**
   - A smart-home hub on `lan` can open a connection *to* an IoT device, and Linux's stateful connection tracker (`ct state established,related`) lets the reply packets come back.
   - An IoT device can **never** start a new connection into `lan` or to the router's SSH or phone ports.
3. **DNS Fencing & Privacy:**
   - Many smart devices hardcode external DNS servers (like `8.8.8.8`) to bypass local blocking. The router intercepts all port-53 traffic (`DNAT`) and redirects it to its own `dnsmasq`, which sends encrypted lookups upstream using **DNS-over-HTTPS (DoH)**, while blocking outbound DNS-over-TLS (port 853).
4. **Fair Queuing with CAKE (SQM — Smart Queue Management):**
   - When one device downloads a huge file, cheap routers let packets pile up in a giant queue (**bufferbloat**), adding hundreds of milliseconds of delay that ruins voice calls.
   - **CAKE** caps the link slightly below its true maximum and gives small interactive packets (like voice and DNS) priority ahead of bulk downloads.
   - **Classic Trap:** On a LAN bridge interface, "egress" (packets leaving the router *into* the LAN) is actually the **clients' download** speed! Mixing up ingress and egress swaps your upload and download caps.

---

## 3. Dual-WAN Failover: Fibre + 4G LTE

If your main Fibre internet cuts out, how does the router switch automatically to the built-in 4G LTE modem—and switch *back* when Fibre recovers?

### Route Metrics (Simple & Deterministic)
Linux chooses the default route with the **lowest metric number**:
- **Primary (Fibre PPPoE):** `metric 10`. Configured with fast **LCP echo keepalives** (5 missed pings, 1 second apart). If the fibre cable is cut, `pppd` tears down the interface and removes the `metric 10` route within ~5–8 seconds.
- **Backup (LTE `usb0`):** `metric 20`, kept registered in standby. The instant `metric 10` disappears, Linux automatically sends packets out `metric 20` (LTE).

### Three Hidden Multi-WAN Traps
1. **The `nf_conntrack` Pinning Bug (Failback):**
   - When Fibre comes back, `metric 10` returns. **New** connections use Fibre right away.
   - However, **existing** long-lived flows (like UDP SIP phone registrations or VPN tunnels) stay pinned to the LTE interface's NAT entry in Linux's connection-tracking table (`nf_conntrack`)!
   - **Fix:** Run a hotplug script when Fibre comes back up to flush stale LTE conntrack entries so flows move back to Fibre immediately.
2. **Strict Reverse Path Filtering (`rp_filter=1`):**
   - Strict `rp_filter` tells Linux: *"Drop any packet arriving on an interface that isn't currently the best route back to that source IP."*
   - In a dual-WAN router, health-check replies or returning packets on the secondary LTE interface (`metric 20`) get silently dropped while Fibre (`metric 10`) is active!
   - **Fix:** Set **loose mode** (`net.ipv4.conf.all.rp_filter=2`), which checks only that *some* route exists to the source.
3. **Metered Cellular Policy:**
   - While on LTE backup, a firewall rule blocks `guest` Wi-Fi from forwarding out `usb0`, and the phone daemon refuses non-emergency cellular voice calls so a **CSFB** (*Circuit-Switched Fallback*—when a 4G modem drops to 3G/2G to make a voice call) doesn't knock the house offline!

> **[Hardware / Hobbyist Track]**
> On an OpenWrt router, run `ip route show default` to inspect your `metric 10` vs. `metric 20` routes, `sysctl net.ipv4.conf.all.rp_filter` to check loose vs. strict mode, and `fw4 check` to validate firewall syntax before reloading. See [Reproduction Cookbook — Phase C](../../reference/reproduction-cookbook.md#phase-c--network--firewall-validation-openwrt).

> **[Grad / Honors Extension]**
> Dual-WAN active/standby routing works cleanly for outbound NATed client flows, but **asymmetric routing** occurs whenever inbound packets arrive on WAN B while the router's default route points out WAN A. Solving this for multi-homed servers requires **Policy-Based Routing (PBR)** using `ip rule` + per-WAN routing tables (`table 100` for Fibre, `table 200` for LTE) combined with `nftables` `ct mark` connection marking so reply packets always exit the exact WAN interface on which the SYN arrived.

---

## Next Step

1. Answer [check-yourself.md](./check-yourself.md) in your own words.
2. Continue to [Module 03: Embedded Threat Models, Toll Fraud & Local Trust Boundaries](../03-embedded-security-and-trust-boundaries/lesson.md).
