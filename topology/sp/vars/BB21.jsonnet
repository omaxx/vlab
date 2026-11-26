// BB21 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.3/24",
    },
    "lo0": {
      ip: "10.0.0.21/32",
      ipv6: "fd00::21/128",
      iso: "49.0002.0100.0000.0021.00",
    },
    "ge-0/0/0": {
      description: "-> BB11 : ge-0/0/0",
      ip: "10.0.13.3/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB12 : ge-0/0/1",
      ip: "10.0.23.3/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/2": {
      description: "-> BB22 : ge-0/0/2",
      ip: "10.0.34.3/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/3": {
      description: "-> PE21 : ge-0/0/0",
      ip: "10.2.37.3/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/4": {
      description: "-> PE22 : ge-0/0/1",
      ip: "10.2.38.3/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/5": {
      description: "-> BB1 : ge-0/0/1",
      ip: "10.0.35.3/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
  },
}
