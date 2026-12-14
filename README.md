# Joke App: Kubernetes em ação

Projeto de estudo para **ver o Kubernetes funcionando na prática**, em uma máquina local. A aplicação é simples de propósito: uma API em Flask que devolve uma piada aleatória e o nome do pod que respondeu. Assim dá para enxergar o que o Kubernetes está fazendo por trás.

Com ela é possível observar:

- **Réplicas:** várias cópias do mesmo app rodando ao mesmo tempo.
- **Balanceamento de carga:** o Service distribuindo as requisições entre os pods.
- **Rolling update:** a troca da v1 pela v2 sem o app sair do ar.
- **Rollback:** a volta para a versão anterior com um único comando.

## Stack

| Ferramenta | Papel |
|---|---|
| Python + Flask | A aplicação (`app.py`) |
| Docker | Empacota o app em uma imagem |
| [kind](https://kind.sigs.k8s.io/) | Cria um cluster Kubernetes local dentro de containers Docker |
| kubectl | Linha de comando para conversar com o cluster |

## Estrutura

```
.
├── app.py            # API Flask: devolve uma piada + o hostname do pod
├── Dockerfile        # Imagem do app
├── deployment.yaml   # Deployment: 3 réplicas do container
└── service.yaml      # Service NodePort: balanceia o tráfego entre os pods
```

Exemplo de resposta:

```
Why can't a bicycle stand on its own? It's two tired
[V2] (Serverd by: joke-deployment-755f899747-47hk6)
```

## Pré-requisitos

- Docker
- [kubectl](https://kubernetes.io/docs/tasks/tools/)
- [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation)

## Passo a passo

### 1. Criar o cluster

```bash
kind create cluster --name joke
kubectl get nodes
```

### 2. Construir as imagens (v1 e v2)

A diferença entre as versões é o marcador `[V2]` na resposta do `app.py`.

```bash
# v1: sem o marcador [V2] no return de tell_a_joke()
docker build -t joke-app:1.0 .

# v2: com o marcador [V2] (versão atual do app.py)
docker build -t joke-app:2.0 .
```

### 3. Carregar as imagens no cluster

O cluster do kind **não enxerga as imagens do Docker local**. Sem este passo, os pods ficam em `ImagePullBackOff`.

```bash
kind load docker-image joke-app:1.0 --name joke
kind load docker-image joke-app:2.0 --name joke
```

### 4. Subir o app

```bash
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl get pods,svc
```

### 5. Acessar pelo localhost

Com o kind, a porta do NodePort é aberta **dentro do container que faz o papel de nó**, e não na sua máquina. Por isso `curl localhost:<nodePort>` não funciona direto. Duas formas de resolver:

**a) `port-forward`:** é rápido, mas sempre cai no **mesmo pod** e não mostra o balanceamento.

```bash
kubectl port-forward service/joke-service 8081:80
curl http://127.0.0.1:8081
```

**b) Proxy na frente do nó:** passa pelo Service, então mostra o balanceamento entre os pods.

```bash
NODE_PORT=$(kubectl get svc joke-service -o jsonpath='{.spec.ports[0].nodePort}')
docker run -d --name kind-proxy --network kind -p 30080:$NODE_PORT \
  alpine/socat TCP-LISTEN:$NODE_PORT,fork,reuseaddr TCP:joke-control-plane:$NODE_PORT

curl http://127.0.0.1:30080
```

> Use `127.0.0.1`, e não `localhost`. O curl tenta primeiro o IPv6 (`::1`), o Docker aceita a conexão e depois a derruba, o que gera o erro `curl: (56)`.

## Experimentos

### Ver o balanceamento de carga

```bash
for i in $(seq 1 10); do curl -s http://127.0.0.1:30080 | tail -1; done
```

As respostas vêm de pods diferentes. A escolha é **aleatória por conexão**, e não em rodízio, então é normal o mesmo pod aparecer duas vezes seguidas.

Também é possível testar de dentro do cluster:

```bash
kubectl run curl-test --rm -i --restart=Never --image=curlimages/curl -- \
  sh -c 'for i in $(seq 1 10); do curl -s http://joke-service | tail -1; done'
```

### Ver o rolling update em tempo real

**Terminal 1:** requisições contínuas.

```bash
while true; do
  out=$(curl -s --max-time 1 http://127.0.0.1:30080) && echo "$out" | tail -1 || echo "FALHOU"
  sleep 0.3
done
```

**Terminal 2:** dispara a atualização e acompanha os pods.

```bash
kubectl set image deployment/joke-deployment joke-container=joke-app:2.0
kubectl get pods -w
```

Os pods novos sobem e os antigos são removidos um de cada vez. No terminal 1, as respostas sem marcador dão lugar às respostas `[V2]` sem nenhum `FALHOU`, ou seja, sem o app sair do ar.

> Dica: adicione `minReadySeconds: 5` no `spec` do `deployment.yaml` para deixar a troca mais lenta e fácil de acompanhar.

### Rollback

```bash
kubectl rollout undo deployment/joke-deployment
kubectl rollout history deployment/joke-deployment
```

## Aprendizados

- **NodePort no kind:** o "nó" é um container Docker, então a porta precisa ser repassada para o host, seja com `extraPortMappings` na configuração do kind ou com um proxy.
- **`port-forward` não balanceia:** ele escolhe um único pod e manda tudo para ele.
- **Rolling update protege o app:** quando a imagem nova falhou (`ImagePullBackOff`), o Kubernetes manteve os pods antigos rodando até o problema ser resolvido.
- **Nomes no Kubernetes:** precisam ser minúsculos (RFC 1123). `joke-Deployment` é rejeitado.

## Limpeza

```bash
docker rm -f kind-proxy
kind delete cluster --name joke
```
