storage "file" {
  path = "/openbao/data"
}

listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_disable = 1
}
api_addr = "http://0.0.0.0:8200"
disable_mlock = true

ui = true

// # Enable audit logging
// audit "file" {
//   path = "/openbao/logs/audit.log"
// }

// # Enable system logs
// log_level = "info"