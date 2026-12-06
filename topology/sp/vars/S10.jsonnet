// S10 template vars (configs/user_data.j2, configs/network_config.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "eth0": {
      description: "-> mgmt-1",
      ip: "172.255.1.110/24",
      gateway: "172.255.1.254",  // default: internet via mgmt-1 NAT
      dns: ["172.255.1.254"],
    },
    "eth1": {
      description: "-> CE10 : ge-0/0/2",
      ip: "192.168.10.1/24",
      routes: {
        "10.0.0.0/8": "192.168.10.254",
        "192.168.0.0/16": "192.168.10.254",
      },
    },
  },
}
