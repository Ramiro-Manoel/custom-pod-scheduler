# Custom Pod Scheduler

Simulador concorrente de um orquestrador de contêineres inspirado no Kubernetes, desenvolvido para a disciplina de **Análise e Aplicação de Sistemas Operacionais** da **Unisinos**.

O sistema implementa o paradigma **Produtor-Consumidor** com **Multithreading** em Python, escalonando PODs em nós Workers com um algoritmo **Best-Fit de score ponderado** com **4 métricas de alocação** — uma a mais que o padrão do Kubernetes.

## Vídeo de Apresentação

[![Assistir no YouTube](https://img.youtube.com/vi/pWWHKvst1Oc/0.jpg)](https://www.youtube.com/watch?v=pWWHKvst1Oc)

---

## Arquitetura

O sistema é composto por um **nodo Master** e três **nodos Workers**. A thread principal atua como produtora, criando os pods e os inserindo em uma fila compartilhada. O Master executa uma thread separada que atua como consumidora: ela retira cada pod da fila, calcula o melhor worker disponível com base no score ponderado e realiza a alocação. Quando todos os pods são enviados, a thread produtora insere um sinal de encerramento (*Poison Pill*) na fila, fazendo o scheduler finalizar de forma segura.

### Componentes

| Arquivo | Responsabilidade |
|---------|-----------------|
| `master.py` | Nodo Master — gerencia a fila, os workers e a thread do scheduler |
| `scheduler.py` | Classe base `Scheduler` + `CustomScheduler` + `K8sDefaultScheduler` |
| `worker.py` | Nodo Worker — controle de recursos, alocação e score de disponibilidade |
| `pod.py` | Definição de um POD com seus requisitos computacionais |
| `charts.py` | Geração dos gráficos de análise dos resultados |
| `main.py` | Ponto de entrada — executa os dois schedulers e exibe as estatísticas |

---

## Conceitos de Sistemas Operacionais Aplicados

| Conceito | Como é utilizado |
|----------|-----------------|
| **Produtor-Consumidor** | Thread principal produz os pods; thread do scheduler consome e processa |
| **Multithreading** | `threading.Thread` executa o scheduler de forma concorrente com o produtor |
| **Sincronização** | `queue.Queue` utiliza locks internos, evitando race conditions |
| **Poison Pill** | Um valor `None` na fila sinaliza o encerramento gracioso do scheduler |

---

## Métricas de Alocação

O escalonador padrão do Kubernetes considera apenas **CPU e Memória**. Este projeto adiciona mais duas métricas:

| # | Métrica | Descrição |
|---|---------|-----------|
| 1 | CPU | Cores necessários pelo pod |
| 2 | Memória | RAM necessária (MB) |
| 3 | Disco | Armazenamento necessário (GB) |
| 4 | Latência de rede | O pod só é alocado em workers cuja latência esteja dentro da tolerância do pod (ms) |

---

## Algoritmo de Escalonamento

O `CustomScheduler` utiliza um **score ponderado de disponibilidade** para sempre escolher o worker com maior folga relativa, distribuindo a carga de forma mais equilibrada entre os nós.

```
score = (cpu_livre  / cpu_total)    × 0.4
      + (mem_livre  / mem_total)    × 0.3
      + (disk_livre / disk_total)   × 0.2
      + (1 - latência / 200ms)      × 0.1
```

O `K8sDefaultScheduler` simula o comportamento original do Kubernetes: **First-Fit usando apenas CPU e Memória**, alocando o pod no primeiro worker que couber.

---

## Resultados

### Distribuição de Pods por Worker

![Distribuição de Pods](charts/chart_pod_distribution.png)

A quantidade de pods por worker é similar entre os dois schedulers neste cenário. 

### Utilização de Recursos por Worker

![Utilização de Recursos](charts/chart_resource_utilization.png)

Com o scheduler customizado, nenhum worker atinge 100% de utilização em nenhuma métrica, indicando que o algoritmo preserva margem de folga em todos os nós. 
Com o scheduler padrão do Kubernetes, os Workers 1 e 2 atingem 100% de CPU antes que o Worker 3 seja aproveitado, o que pode causar falhas de alocação em cenários de maior carga.

### Utilização Média: Customizado vs Kubernetes Padrão

![Comparação de Schedulers](charts/chart_scheduler_comparison.png)

A comparação das médias evidencia que o scheduler customizado distribui a carga de forma mais uniforme entre os recursos. O Kubernetes padrão apresenta maior utilização média de CPU nos primeiros workers, enquanto disco e memória ficam desproporcionalmente ociosos — resultado direto de ignorar essas métricas na decisão de alocação.

### Resumo de Alocações

![Resumo de Alocações](charts/chart_allocation_summary.png)

Dos 14 pods submetidos, 13 foram alocados com sucesso (92,9%) em ambos os schedulers. O único pod não alocado (Pod 12) exige recursos extremos — 16 cores, 32 GB de RAM, 1 TB de disco e latência abaixo de 10ms — que nenhum worker do cluster consegue atender simultaneamente. Nos demais pods, o scheduler customizado demonstra a mesma taxa de sucesso do Kubernetes padrão, porém com distribuição de carga mais equilibrada.

---

## Como Executar

### Pré-requisitos

- Python 3.9 ou superior
- matplotlib, numpy

```bash
pip install matplotlib numpy
```

### Passo a Passo

```bash
git clone https://github.com/Ramiro-Manoel/custom-pod-scheduler.git
cd custom-pod-scheduler
python src/main.py
```

### Saída esperada

O programa exibe em sequência:
1. Log de alocação de cada pod em tempo real, com o worker escolhido
2. Estado final de cada Worker (CPU/MEM/DISK usados e disponíveis)
3. Análise estatística (taxa de sucesso, recurso gargalo, worker mais carregado)
4. Tabela comparativa entre o scheduler customizado e o padrão do Kubernetes
5. Quatro gráficos salvos como arquivos `.png` na raiz do projeto
