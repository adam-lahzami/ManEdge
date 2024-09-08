#netstat -aon | findstr :443

Get-Process -Id (Get-NetTCPConnection -LocalPort 443).OwningProcess