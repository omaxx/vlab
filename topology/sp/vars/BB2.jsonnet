// BB2 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.12/24",
    },
    "lo0": {
      ip: "10.0.0.2/32",
      ipv6: "fd00::2/128",
      iso: "49.0000.0100.0000.0002.00",
    },
    "ge-0/0/0": {
      description: "-> BB12 : ge-0/0/5",
      ip: "10.0.26.6/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
    "ge-0/0/1": {
      description: "-> BB22 : ge-0/0/5",
      ip: "10.0.46.6/24",
      ipv6: true,
      iso: true,
      mpls: true,
    },
  },
}
