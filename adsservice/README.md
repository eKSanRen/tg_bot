# adsservice
单个服务最小化代码


# 部署

```shell
(cd deploy/ && docker-compose up -d --build)
```
```shell 进容器
docker exec -it adsservice-control bash
```
```shell 看打印
docker logs -f adsservice-control --since 5m
```