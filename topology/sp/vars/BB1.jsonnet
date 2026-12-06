// BB1 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.11/24",
    },
    "lo0": {
      ip: "10.0.0.1/32",
      ipv6: "fd00::1/128",
      iso: "49.0000.0100.0000.0001.00",
    },
    "ge-0/0/0": {
      description: "-> BB11 : ge-0/0/5",
      ip: "10.0.15.5/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB21 : ge-0/0/5",
      ip: "10.0.35.5/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
  },
}
