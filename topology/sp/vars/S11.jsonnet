// S11 template vars (configs/user_data.j2, configs/network_config.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "eth0": {
      description: "-> mgmt-1",
      ip: "172.255.1.111/24",
      gateway: "172.255.1.254",  // default: internet via mgmt-1 NAT
      dns: ["172.255.1.254"],
    },
    "eth1": {
      description: "-> PE11 : ge-0/0/4",
      ip: "192.168.11.1/24",
      routes: {
        "10.0.0.0/8": "192.168.11.254",
        "192.168.0.0/16": "192.168.11.254",
      },
    },
  },
}
