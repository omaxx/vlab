// PE12 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.6/24",
    },
    "lo0": {
      ip: "10.1.0.2/32",
      ipv6: "fd00::1:0:2/128",
      iso: "49.0001.0100.0100.0002.00",
    },
    "ge-0/0/0": {
      description: "-> BB12 : ge-0/0/3",
      ip: "10.1.26.6/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB11 : ge-0/0/4",
      ip: "10.1.16.6/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/2": {
      description: "-> PE11 : ge-0/0/2",
      ip: "10.1.56.6/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/3": {
      description: "-> CE10 : ge-0/0/1",
      ip: "10.10.69.6/24",
    },
    "ge-0/0/4": {
      description: "-> S12",
      ip: "192.168.12.254/24",
    },
  },
}
