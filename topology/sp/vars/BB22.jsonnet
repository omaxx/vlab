// BB22 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.4/24",
    },
    "lo0": {
      ip: "10.0.0.22/32",
      ipv6: "fd00::22/128",
      iso: "49.0002.0100.0000.0022.00",
    },
    "ge-0/0/0": {
      description: "-> BB12 : ge-0/0/0",
      ip: "10.0.24.4/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB11 : ge-0/0/1",
      ip: "10.0.14.4/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/2": {
      description: "-> BB21 : ge-0/0/2",
      ip: "10.0.34.4/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/3": {
      description: "-> PE22 : ge-0/0/0",
      ip: "10.2.48.4/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/4": {
      description: "-> PE21 : ge-0/0/1",
      ip: "10.2.47.4/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/5": {
      description: "-> BB2 : ge-0/0/1",
      ip: "10.0.46.4/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
  },
}
