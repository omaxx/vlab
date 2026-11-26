// BB11 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.1/24",
    },
    "lo0": {
      ip: "10.0.0.11/32",
      ipv6: "fd00::11/128",
      iso: "49.0001.0100.0000.0011.00",
    },
    "ge-0/0/0": {
      description: "-> BB21 : ge-0/0/0",
      ip: "10.0.13.1/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB22 : ge-0/0/1",
      ip: "10.0.14.1/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/2": {
      description: "-> BB12 : ge-0/0/2",
      ip: "10.0.12.1/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/3": {
      description: "-> PE11 : ge-0/0/0",
      ip: "10.1.15.1/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/4": {
      description: "-> PE12 : ge-0/0/1",
      ip: "10.1.16.1/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/5": {
      description: "-> BB1 : ge-0/0/0",
      ip: "10.0.15.1/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
  },
}
