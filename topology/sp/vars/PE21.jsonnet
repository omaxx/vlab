// PE21 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.7/24",
    },
    "lo0": {
      ip: "10.2.0.1/32",
      ipv6: "fd00::2:0:1/128",
      iso: "49.0002.0100.0200.0001.00",
    },
    "ge-0/0/0": {
      description: "-> BB21 : ge-0/0/3",
      ip: "10.2.37.7/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB22 : ge-0/0/4",
      ip: "10.2.47.7/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/2": {
      description: "-> PE22 : ge-0/0/2",
      ip: "10.2.78.7/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/3": {
      description: "-> CE20 : ge-0/0/0",
      ip: "10.20.79.7/24",
    },
    "ge-0/0/4": {
      description: "-> S21",
      ip: "192.168.21.254/24",
    },
  },
}
