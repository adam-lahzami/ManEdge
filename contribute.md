## Contributing
### Documentation
Convert json spec files into yaml

```shell 
cd services/auth/docs/openapi.json
yq -p json -o yaml openapi.json > openapi.yaml
```

Generate unified api spec file
```shell 
openapi-merge-cli --config merge-config.json
```

```shell 
curl -k -X POST https://localhost:443/device/new --cert client-example.crt --key client-example.key --cacert issuing_ca.crt -H "accept: application/json" -d ''
```
