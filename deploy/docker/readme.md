# log in with the ManEdgeOnDocker user

````shell
sudo useradd -m -s /bin/bash ManEdgeOnDocker
sudo passwd ManEdgeOnDocker
````

Generate server certificate
````shell
certbot certonly --standalone   --key-type ecdsa   --elliptic-curve secp384r1   -d manedge.app
````

