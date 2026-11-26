// CE10 template vars (configs/vmx.conf.j2)
(import 'common.libsonnet') + {
  interfaces: {
    "fxp0": {
      ip: "172.255.1.10/24",
    },
    "lo0": {
      ip: "10.10.0.1/32",
    },
    "ge-0/0/0": {
      description: "-> PE11 : ge-0/0/3",
      ip: "10.10.59.9/24",
    },
    "ge-0/0/1": {
      description: "-> PE12 : ge-0/0/3",
      ip: "10.10.69.9/24",
    },
    "ge-0/0/2": {
      description: "-> S10",
      ip: "192.168.10.254/24",
    },
  },
}
