// S22 vars (linux: cloud-init user and port config)
(import 'common.libsonnet') + {
  interfaces: {
    "port1": {
      description: "-> mgmt-1",
      ip: "172.255.1.122/24",
      gateway: "172.255.1.254",  // default: internet via mgmt-1 NAT
      dns: ["172.255.1.254"],
    },
    "port2": {
      description: "-> PE22 : ge-0/0/4",
      ip: "192.168.22.1/24",
      routes: {
        "10.0.0.0/8": "192.168.22.254",
        "192.168.0.0/16": "192.168.22.254",
      },
    },
  },
}
