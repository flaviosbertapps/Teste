# Plano: resgate de fotos importantes do WhatsApp

> Status: **rascunho, nada implementado**. Projeto independente do mapa eleitoral deste repositório; se avançar, deve ir para um repositório próprio.
> Data: 27/12/2026

## 1. Problema

O backup do Google Photos é ligado ou desligado por pasta. Todas as fotos recebidas no WhatsApp caem na mesma pasta, então ou sobe tudo (com memes) ou não sobe nada (e se perdem fotos importantes). Hoje a separação é manual e falha quando alguém esquece.

O erro tem custo desigual, e isso orienta todo o plano:

| Erro | Consequência |
|---|---|
| Meme vai para a nuvem | Pequeno: ocupa espaço e pode ser apagado depois |
| Foto importante não vai | Grande: perda permanente e **silenciosa** |

Na dúvida, o sistema deve **salvar**.

## 2. Fase 0: tentar resolver sem app

**O app só se justifica se esta fase falhar.**

### Configuração

1. **WhatsApp > Configurações > Conversas > Visibilidade de mídia: desligar.** Vira o padrão das conversas.
2. **Grupo da família > Dados do grupo > Visibilidade de mídia: Sim.** Repetir nas poucas conversas que importam.
3. **WhatsApp > Armazenamento e dados:** conferir se o download automático de fotos está ligado, inclusive em dados móveis. Foto não baixada não entra em backup nenhum.
4. **Google Photos > Backup > Pastas do dispositivo:** ligar `WhatsApp Images` (e `WhatsApp Video`, se quiser vídeos).
5. **Google Photos > Configurações > Preferências > Visualização de fotos > Ocultar itens de outros apps** (nome pode variar). Tira memes, GIFs e capturas da linha do tempo; há ajuste por app.
6. Foto importante em conversa desligada: abrir no WhatsApp e usar **⋮ > Salvar**.

### Teste obrigatório

O passo 4 depende de uma suposição: que o Google Photos ignora a mídia das conversas desligadas. O WhatsApp a guarda numa subpasta `Private`, com `.nomedia`, que o Android não indexa. Não achei confirmação oficial do efeito no backup.

- [ ] Receber uma foto numa conversa **desligada**: ela **não** deve aparecer em photos.google.com.
- [ ] Receber uma foto no grupo **ligado**: ela **deve** aparecer.
- [ ] Usar **⋮ > Salvar** numa conversa desligada: a foto **deve** aparecer.

**Cuidado:** ligar a pasta pode enviar também todo o acervo antigo dela. A visibilidade só vale para mídia nova. Limpe a pasta antes ou aceite esse envio único.

### O que a Fase 0 não resolve

- Memes enviados **dentro** do grupo da família sobem. O passo 5 os esconde, mas não evita o envio.
- Foto importante de conversa desligada continua dependendo de ação manual.
- O acervo antigo não é triado.

### Decisão após 2 semanas

- Quantas fotos importantes ficaram de fora? Quantos memes subiram, e isso incomodou?
- **Seguir para o app só se** alguma foto importante se perdeu ou se os memes do grupo ainda incomodam mesmo ocultos.

## 3. Restrições que moldam o app

| Restrição | Efeito no projeto |
|---|---|
| Desde 31/03/2025, a API do Google Photos só lista itens **criados pelo próprio app** | **Não dá para perguntar "esta foto já está na nuvem?"**. Ver seção 4 |
| O arquivo não informa de qual conversa veio, e o WhatsApp remove o EXIF | "Veio do grupo da família" não está disponível como sinal direto |
| Mídia de conversa desligada fica fora do MediaStore | O app só enxerga conversas com visibilidade **ligada**, salvo com acesso a todos os arquivos |
| Mover ou apagar arquivo de outro app exige confirmação do usuário | O app **copia**, não move |
| A Play Store restringe acesso amplo a fotos a apps cuja função central exija isso | Publicar exige justificativa e análise. Para uso pessoal, não publicar |
| Verificação de desenvolvedor já vale no Brasil desde 30/09/2026 | Instalar via **ADB** segue livre. Para passar a outras pessoas, rever as regras na época |

## 4. Solução

**O app não envia nada.** Ele copia as fotos selecionadas para `Pictures/Importantes`, pasta com backup ligado no Google Photos. A pasta do WhatsApp fica com backup desligado. É o processo manual atual, automatizado.

Vantagens: sem login Google, sem servidor, sem permissão de internet. As fotos da família não saem do aparelho por meio do app.

**"Ainda não está na nuvem"** vira uma aproximação local:

- a pasta do WhatsApp não tem backup, logo o que está só nela não subiu por esse caminho;
- o app guarda o hash (SHA-256) de tudo que já copiou, mesmo que a cópia seja apagada depois;
- antes de copiar, compara com as pastas que têm backup.

Limite: o app sabe que **copiou**, não que o Google Photos **enviou**. A interface deve dizer "copiada", nunca "salva na nuvem".

```
WhatsApp Images ──> Detector ──> Sinais ──> Pontuação ─┬─ alta ──> Pictures/Importantes ──> Google Photos
                 (WorkManager) (no aparelho)           ├─ dúvida > fila de revisão
                                                       └─ baixa ─> ignorada (auditável)
```

### Sinais

| Sinal | Indica | Observação |
|---|---|---|
| Rostos (quantidade e tamanho) | Importante | Detecta rosto, **não** reconhece quem é. Memes também têm rostos |
| Proporção de texto na imagem | Meme, "bom dia", captura | Documento e receita também têm texto: mandar para revisão |
| Mesma imagem recebida várias vezes (hash perceptual) | Viral | Uma foto da família repassada também repete |
| Dimensões e proporção | Captura ou arte | Sinal fraco |
| Semelhança com fotos já escolhidas | Importante | **Provavelmente o mais forte**; ver abaixo |

**Os rótulos de treino já existem:** a pasta para onde as fotos são movidas à mão é um conjunto de exemplos positivos. O que ficou na pasta do WhatsApp serve como negativo, com ruído, porque inclui importantes esquecidas. Um modelo pronto transforma cada imagem em vetor, e um classificador simples aprende o critério pessoal. Não é preciso treinar rede neural.

Fora do escopo inicial:

- **Reconhecer pessoas da família:** exige outro modelo e cadastro de rostos. Só se o restante não bastar.
- **Ler notificações para descobrir a conversa:** frágil (conversas silenciadas, notificações agrupadas, mudanças do WhatsApp) e exige permissão muito invasiva.
- **IA em nuvem:** enviaria fotos da família a terceiros.

### Faixas de decisão

- **Alta:** copia sem perguntar.
- **Dúvida:** entra numa revisão semanal, com deslizar para salvar ou ignorar. Cada resposta ensina o classificador.
- **Baixa:** ignora, mas fica listada. A revisão traz sempre uma amostra dessas, a única forma de perceber importantes perdidas.

## 5. Fase 1: provar a classificação antes do app

O maior risco é o classificador não ser bom o bastante, e isso se descobre sem escrever um app. Um script Python no computador, com fotos copiadas do celular:

1. Pasta de resgatadas: positivos. Amostra de 500 a 1.000 da pasta do WhatsApp, **revisada à mão**: negativos e importantes esquecidas.
2. Extrair os sinais e separar treino e teste **por data** (treina no passado, testa no mais recente).
3. Comparar três opções: salvar tudo, regras simples (rosto e pouco texto), classificador pessoal.

**Critério para seguir:**

- pelo menos **95%** das importantes na faixa alta ou de dúvida;
- pelo menos **70%** dos memes descartados sem revisão;
- no máximo cerca de **20 fotos por semana** para revisar.

São metas iniciais, a ajustar com os dados. Se as regras simples atingirem, dispensar o classificador. Se nada atingir, **parar**: um app que perde fotos em silêncio é pior que o processo manual, porque a pessoa deixa de conferir.

As fotos ficam apenas no computador e **nunca** entram no repositório.

## 6. Fase 2: MVP

**Stack:** Kotlin, Jetpack Compose, Room, WorkManager, ML Kit (rostos e texto, no aparelho).

**Inclui**

- Escolha das pastas de origem e destino e varredura do acervo antigo, retomável.
- Detecção de fotos novas: gatilho do MediaStore, mais varredura diária como rede de segurança (fabricantes costumam matar tarefas em segundo plano).
- Cópia com verificação de hash e registro do que já foi processado.
- Fila de revisão, lista de ignoradas e botão de desfazer.
- Aviso quando a varredura não roda há mais de 3 dias.

**Não inclui:** vídeos, Telegram, exclusão de originais, publicação na Play Store.

**Permissões:** `READ_MEDIA_IMAGES` com acesso total (no Android 14+, "fotos selecionadas" não serve) e `POST_NOTIFICATIONS`. Sem `INTERNET`: conferir no manifesto final, pois bibliotecas podem adicioná-la.

**Dados (Room)**

- `imagem`: uri, sha256, phash, recebida_em, sinais, pontuação, faixa, estado
- `decisao`: imagem, escolha, origem (automática ou pessoa), data
- `modelo`: versão, pesos, métricas

**A validar no aparelho**

- [ ] As fotos do WhatsApp aparecem no MediaStore.
- [ ] A cópia aparece na data certa no Google Photos. Sem EXIF, a data pode virar a da cópia; o nome `IMG-AAAAMMDD-WA0000` traz a data de recebimento.
- [ ] Consumo de bateria na varredura inicial (rodar só carregando).

## 7. Fase 3: aprendizado e extras

Só depois de um mês de uso do MVP: retreino no aparelho com as decisões da revisão, vídeos, outras pastas e, se necessário, reconhecimento de pessoas.

## 8. Riscos

| Risco | Resposta |
|---|---|
| Foto importante descartada em silêncio | Faixa de dúvida ampla, amostra das ignoradas, lista auditável |
| Fila de revisão abandonada | Limite semanal; item sem resposta em 30 dias é **copiado** |
| Tarefa em segundo plano morta pelo sistema | Varredura diária e aviso de inatividade |
| WhatsApp muda a pasta | Pasta configurável e alerta se nada novo aparecer |
| Espaço duplicado no celular | "Liberar espaço" do Google Photos remove as cópias já enviadas |
| Backup desligado ou nuvem cheia | O app não consegue detectar; lembrete mensal para conferir |

## 9. Decisões pendentes

- [ ] A Fase 0 resolve? (testar primeiro)
- [ ] O incômodo é **espaço** ou **poluição visual**? Se for só visual, ligar o backup de tudo e ocultar pode bastar.
- [ ] Vídeos importam? Pesam bem mais que fotos.
- [ ] Quantas fotos há na pasta de resgatadas? Menos de umas 200 enfraquece o classificador pessoal.
- [ ] Uso só pessoal ou também da família?

## 10. Fontes e grau de confiança

Confirmado em documentação ou em mais de uma fonte, lidas em boa parte por resumo de busca:

- [WhatsApp: visibilidade de mídia](https://faq.whatsapp.com/476272750957554/?cms_platform=android)
- [Google Photos: ocultar itens de outros apps](https://www.androidauthority.com/google-photos-hide-clutter-feature-rollout-3523363/)
- [Google Photos: mudanças na API](https://developers.google.com/photos/support/updates)
- [Android: arquivos de mídia de outros apps](https://developer.android.com/training/data-storage/shared/media)
- [Play Store: política de fotos e vídeos](https://support.google.com/googleplay/android-developer/answer/14115180)
- [Verificação de desenvolvedor e ADB](https://www.androidauthority.com/how-to-bypass-android-developer-verification-sideloading-rules-3718002/)

Fonte única: [pasta `Private` do WhatsApp](https://www.journeybytes.com/what-is-private-folder-inside-whatsapp/) (2021).

**Não confirmado, testar no aparelho:** o Google Photos ignorar a pasta `Private`; "Salvar" colocar a foto numa pasta com backup; a data das cópias; os nomes exatos dos menus em português.
