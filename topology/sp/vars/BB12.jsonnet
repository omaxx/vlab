// BB12 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.2/24",
    },
    "lo0": {
      ip: "10.0.0.12/32",
      ipv6: "fd00::12/128",
      iso: "49.0001.0100.0000.0012.00",
    },
    "ge-0/0/0": {
      description: "-> BB22 : ge-0/0/0",
      ip: "10.0.24.2/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB21 : ge-0/0/1",
      ip: "10.0.23.2/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/2": {
      description: "-> BB11 : ge-0/0/2",
      ip: "10.0.12.2/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/3": {
      description: "-> PE12 : ge-0/0/0",
      ip: "10.1.26.2/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/4": {
      description: "-> PE11 : ge-0/0/1",
      ip: "10.1.25.2/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/5": {
      description: "-> BB2 : ge-0/0/0",
      ip: "10.0.26.2/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
  },
}
