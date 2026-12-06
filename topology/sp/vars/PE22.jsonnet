// PE22 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.8/24",
    },
    "lo0": {
      ip: "10.2.0.2/32",
      ipv6: "fd00::2:0:2/128",
      iso: "49.0002.0100.0200.0002.00",
    },
    "ge-0/0/0": {
      description: "-> BB22 : ge-0/0/3",
      ip: "10.2.48.8/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB21 : ge-0/0/4",
      ip: "10.2.38.8/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/2": {
      description: "-> PE21 : ge-0/0/2",
      ip: "10.2.78.8/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/3": {
      description: "-> CE20 : ge-0/0/1",
      ip: "10.20.89.8/24",
    },
    "ge-0/0/4": {
      description: "-> S22",
      ip: "192.168.22.254/24",
    },
  },
}
