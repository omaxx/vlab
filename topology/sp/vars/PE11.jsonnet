// PE11 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.5/24",
    },
    "lo0": {
      ip: "10.1.0.1/32",
      ipv6: "fd00::1:0:1/128",
      iso: "49.0001.0100.0100.0001.00",
    },
    "ge-0/0/0": {
      description: "-> BB11 : ge-0/0/3",
      ip: "10.1.15.5/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB12 : ge-0/0/4",
      ip: "10.1.25.5/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/2": {
      description: "-> PE12 : ge-0/0/2",
      ip: "10.1.56.5/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/3": {
      description: "-> CE10 : ge-0/0/0",
      ip: "10.10.59.5/24",
    },
    "ge-0/0/4": {
      description: "-> S11",
      ip: "192.168.11.254/24",
    },
  },
}
