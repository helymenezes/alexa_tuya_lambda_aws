# Manual Completo: Alexa Skill + AWS Lambda (Python) com Tuya

Este manual descreve, de forma detalhada, como implementar uma skill da Alexa com backend em AWS Lambda usando Python e integracao Tuya.

O foco aqui e:

1. Estruturar o codigo da skill.
2. Fazer deploy correto em Lambda propria (conta AWS do desenvolvedor).
3. Configurar variaveis de ambiente.
4. Publicar manifesto/modelo da skill.
5. Evitar os erros mais comuns encontrados em producao.

---

## 1. Arquitetura alvo

Fluxo final:

1. Usuario fala com a Alexa.
2. Alexa identifica intent no modelo de interacao.
3. Alexa invoca Lambda (alias `Release_0`) na regiao correspondente.
4. Lambda executa `lambda_function.lambda_handler`.
5. `utils.py` autentica na Tuya Cloud e envia comando (`ligar/desligar` ou `tap-to-run`).
6. Lambda responde texto para Alexa.

---

## 2. Pre-requisitos

## 2.1 Contas e acessos

1. Conta Amazon Developer (Alexa Skill).
2. Conta AWS com permissao para Lambda, IAM e CloudWatch.
3. Conta Tuya IoT com credenciais validas.

## 2.2 Ferramentas locais

1. Python 3.11+ instalado.
2. `pip` funcionando.
3. ASK CLI instalado (`ask --version`).
4. AWS CLI v2 instalado (`aws --version`).
5. Git instalado e autenticado.

## 2.3 Estrutura esperada do projeto

1. `lambda/lambda_function.py` (entrypoint da Lambda).
2. `lambda/utils.py` (integracao Tuya e utilitarios).
3. `lambda/requirements.txt`.
4. `skill-package/skill.json` (manifesto).
5. `skill-package/interactionModels/custom/pt-BR.json` (modelo de fala).

---

## 3. Variaveis de ambiente

A Lambda em producao nao le `.env` local automaticamente.

O `.env` e util apenas para desenvolvimento local/organizacao. Em producao, configure as variaveis no painel da Lambda (ou AWS CLI).

Variaveis principais usadas pelo codigo:

1. `TUYA_ACCESS_ID`
2. `TUYA_ACCESS_SECRET`
3. `TUYA_ENDPOINT`
4. `TUYA_DEVICE_ID`
5. `TUYA_POWER_CODE`
6. `TUYA_USERNAME`
7. `TUYA_PASSWORD`
8. `TUYA_COUNTRY_CODE`
9. `TUYA_SCHEMA`
10. `TUYA_HOME_ID`
11. `TUYA_SCENE_ID` (ou `TUYA_SCENE_NAME`)

Exemplo de `.env` (nao comitar):

```env
TUYA_ACCESS_ID=SEU_ACCESS_ID
TUYA_ACCESS_SECRET=SEU_ACCESS_SECRET
TUYA_ENDPOINT=https://openapi.tuyaus.com
TUYA_DEVICE_ID=SEU_DEVICE_ID
TUYA_POWER_CODE=switch_2
TUYA_USERNAME=seu_email@exemplo.com
TUYA_PASSWORD=sua_senha
TUYA_COUNTRY_CODE=55
TUYA_SCHEMA=smartlife
TUYA_HOME_ID=123456789
TUYA_SCENE_ID=
TUYA_SCENE_NAME=
```

Garanta no `.gitignore`:

```gitignore
.env
.env.*
```

---

## 4. Dependencias Python

Arquivo `lambda/requirements.txt`:

```txt
boto3==1.28.78
ask-sdk-core==1.19.0
tuya-connector-python==0.1.2
tuya-iot-py-sdk==0.6.6
```

---

## 5. Modelo de interacao (pt-BR)

No arquivo `skill-package/interactionModels/custom/pt-BR.json`, mantenha intents como:

1. `TurnOnLightIntent` com samples: `acender a luz`, `ligar a luz`.
2. `TurnOffLightIntent` com samples: `apagar a luz`, `desligar a luz`.
3. `RunTapToRunIntent` com samples: `executar cena`, `ativar tap to run`.
4. Built-in intents: `AMAZON.HelpIntent`, `AMAZON.StopIntent`, `AMAZON.CancelIntent`, `AMAZON.FallbackIntent`.

Depois de alterar o arquivo, sempre valide JSON localmente.

---

## 6. Backend da skill (Lambda)

`lambda/lambda_function.py` deve conter:

1. `LaunchRequestHandler`.
2. Handler para `TurnOnLightIntent`.
3. Handler para `TurnOffLightIntent`.
4. Handler para `RunTapToRunIntent`.
5. `Help`, `Cancel/Stop`, `Fallback`, `CatchAllExceptionHandler`.

`lambda/utils.py` deve conter:

1. Funcao original `create_presigned_url` (se usada por outros fluxos).
2. Config Tuya via env (`TuyaConfig`).
3. Autenticacao Tuya (`TuyaOpenAPI`).
4. Controle liga/desliga (`set_light_power`, `turn_light_on`, `turn_light_off`).
5. Tap-to-Run (`trigger_tap_to_run`).
6. Tratamento de erro robusto (`TuyaIntegrationError`).

---

## 7. Deploy correto para AWS Lambda (conta propria)

Importante: se o projeto era Alexa-hosted, o endpoint antigo pode apontar para outra conta AWS.

## 7.1 Empacotamento correto (Linux)

Se voce empacotar no Windows sem cuidado, pode quebrar dependencias nativas (exemplo real: erro do `pycryptodome`).

Use wheels Linux:

```powershell
cd lambda
$stamp=Get-Date -Format 'yyyyMMddHHmmss'
$buildDir="build_linux_$stamp"
$zipFile="function_linux_$stamp.zip"
New-Item -ItemType Directory $buildDir | Out-Null

pip install -r requirements.txt `
  --target $buildDir `
  --platform manylinux2014_x86_64 `
  --implementation cp `
  --python-version 3.11 `
  --only-binary=:all:

Copy-Item lambda_function.py,utils.py $buildDir
Compress-Archive -Path "$buildDir\*" -DestinationPath $zipFile -Force
```

## 7.2 Criar role IAM para Lambda

Arquivo `trust-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "lambda.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

Comandos:

```powershell
aws iam create-role `
  --role-name AlexaButssLambdaRole `
  --assume-role-policy-document file://trust-policy.json

aws iam attach-role-policy `
  --role-name AlexaButssLambdaRole `
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

## 7.3 Criar funcoes nas 3 regioes da skill

Regioes comuns para custom skill:

1. `us-east-1` (NA)
2. `eu-west-1` (EU)
3. `us-west-2` (FE)

Exemplo (`us-east-1`):

```powershell
aws lambda create-function `
  --function-name butss-tuya-skill `
  --runtime python3.11 `
  --handler lambda_function.lambda_handler `
  --zip-file fileb://c:\caminho\function_linux_xxx.zip `
  --role arn:aws:iam::SUA_CONTA:role/AlexaButssLambdaRole `
  --timeout 30 `
  --memory-size 256 `
  --region us-east-1
```

Repita para `eu-west-1` e `us-west-2`.

---

## 8. Configurar variaveis TUYA na Lambda

Crie `lambda-env.json`:

```json
{
  "Variables": {
    "TUYA_ACCESS_ID": "SEU_ID",
    "TUYA_ACCESS_SECRET": "SEU_SECRET",
    "TUYA_ENDPOINT": "https://openapi.tuyaus.com",
    "TUYA_DEVICE_ID": "SEU_DEVICE",
    "TUYA_POWER_CODE": "switch_2",
    "TUYA_USERNAME": "seu_email",
    "TUYA_PASSWORD": "sua_senha",
    "TUYA_COUNTRY_CODE": "55",
    "TUYA_SCHEMA": "smartlife",
    "TUYA_HOME_ID": "123456789"
  }
}
```

Aplicar por regiao:

```powershell
aws lambda update-function-configuration `
  --function-name butss-tuya-skill `
  --region us-east-1 `
  --environment file://lambda-env.json
```

Repita para as 3 regioes.

---

## 9. Publicar versao e alias `Release_0`

Alexa costuma apontar para alias. Entao:

```powershell
$v = aws lambda publish-version `
  --function-name butss-tuya-skill `
  --region us-east-1 `
  --query Version --output text

aws lambda create-alias `
  --function-name butss-tuya-skill `
  --name Release_0 `
  --function-version $v `
  --region us-east-1
```

Se alias ja existir:

```powershell
aws lambda update-alias `
  --function-name butss-tuya-skill `
  --name Release_0 `
  --function-version $v `
  --region us-east-1
```

Repita para `eu-west-1` e `us-west-2`.

---

## 10. Permitir invocacao da Alexa

Sem essa permissao, o manifesto falha com erro de trigger invalido.

```powershell
aws lambda add-permission `
  --function-name butss-tuya-skill `
  --qualifier Release_0 `
  --statement-id alexa-skill-trigger `
  --action lambda:InvokeFunction `
  --principal alexa-appkit.amazon.com `
  --event-source-token amzn1.ask.skill.SEU_SKILL_ID `
  --region us-east-1
```

Repita nas 3 regioes.

---

## 11. Atualizar endpoint da skill

No `skill-package/skill.json`, configure ARNs da sua conta:

```json
"uri": "arn:aws:lambda:us-east-1:SUA_CONTA:function:butss-tuya-skill:Release_0"
```

e equivalentes para `EU` e `FE`.

Publicar via SMAPI:

```powershell
ask smapi update-skill-manifest `
  -p default `
  -s amzn1.ask.skill.SEU_SKILL_ID `
  -g development `
  --manifest file:skill-package/skill.json
```

---

## 12. Publicar interaction model

```powershell
ask smapi set-interaction-model `
  -p default `
  -s amzn1.ask.skill.SEU_SKILL_ID `
  -g development `
  -l pt-BR `
  --interaction-model file:skill-package/interactionModels/custom/pt-BR.json
```

Verificar status:

```powershell
ask smapi get-skill-status `
  -p default `
  -s amzn1.ask.skill.SEU_SKILL_ID `
  --resource manifest `
  --resource interactionModel
```

---

## 13. Testes recomendados

## 13.1 Teste tecnico da Lambda (AWS CLI)

Crie payload `LaunchRequest` e invoque:

```powershell
aws lambda invoke `
  --function-name butss-tuya-skill `
  --qualifier Release_0 `
  --region us-east-1 `
  --payload fileb://test-launch.json `
  test-launch-response.json
```

Valide se a resposta tem `outputSpeech`.

## 13.2 Teste funcional Alexa

No Alexa Developer Console (stage development):

1. "Alexa, peca para butss acender a luz"
2. "Alexa, peca para butss apagar a luz"
3. "Alexa, peca para butss executar cena"

---

## 14. Troubleshooting (erros reais)

## 14.1 `ResourceNotFoundException Function not found`

Causa:

1. Conta AWS da CLI diferente da conta onde a Lambda foi criada.

Diagnostico:

```powershell
aws sts get-caller-identity
```

## 14.2 `The trigger setting for the Lambda ... is invalid`

Causa:

1. Falta `add-permission` com principal `alexa-appkit.amazon.com`.

## 14.3 `Cannot load native module ... _cpuid_c`

Causa:

1. Pacote foi montado com binarios Windows e executado em Lambda Linux.

Correcao:

1. Reempacotar com `--platform manylinux2014_x86_64 --only-binary=:all:`.

## 14.4 `ask deploy` avisando sobre Alexa hosted

Causa:

1. Projeto configurado originalmente como hosted.

Correcao:

1. Para migracao para Lambda propria, use SMAPI (`update-skill-manifest`, `set-interaction-model`) e endpoint ARN da sua conta.

## 14.5 `A operacao de confirmacao foi cancelada devido a mensagem de confirmacao vazia`

Causa:

1. Commit Git sem mensagem.

Correcao:

```powershell
git add .
git commit -m "mensagem do commit"
git push
```

---

## 15. Boas praticas de seguranca

1. Nunca comitar `.env`.
2. Rotacionar credenciais expostas em teste/chat.
3. Preferir AWS Secrets Manager para segredos sensiveis.
4. Restringir permissoes IAM ao minimo necessario.
5. Ativar monitoramento via CloudWatch Logs.

---

## 16. Checklist final

1. Lambda criada nas 3 regioes.
2. Alias `Release_0` apontando para versao valida.
3. Permissao de invoke da Alexa aplicada nas 3 regioes.
4. `skill.json` com ARNs da sua conta.
5. Interaction model `pt-BR` build `SUCCEEDED`.
6. Variaveis `TUYA_*` configuradas.
7. Teste de `LaunchRequest` funcionando.
8. Teste por voz funcionando.

##########################################################################################################################

Se todos os itens acima estiverem OK, a skill esta pronta para uso em desenvolvimento e preparada para evolucao.


Excelente. Para evoluir com novas cenas/acoes, recomendo este padrao:

1. **Separar “cena” de “acao de dispositivo”**
- Cena: usa `trigger_tap_to_run` (home/scene).
- Acao: usa comando direto (`device_id` + `power_code`/outro code Tuya).

2. **Criar um catalogo central de comandos**
- Ex.: `lambda/actions-map.json` com:
  - nome falado -> `home_id/scene_id` (cena)
  - nome falado -> `device_id/code/value` (acao)
- Evita hardcode em varios handlers.

3. **Usar intents genericos com slots**
- `RunTapToRunIntent` com slot `sceneName`.
- `DeviceActionIntent` com slots `deviceName` + `actionName`.
- Isso reduz retrabalho quando surgir nova cena.

4. **Padrao de deploy seguro**
- Atualiza codigo/config.
- Publica nova versao da Lambda.
- Move alias `Release_0`.
- Testa com eventos JSON antes de testar por voz.

5. **Checklist para cada nova cena/acao**
- Cena/acao criada no Tuya.
- IDs/codes validados.
- Mapeamento atualizado.
- Evento de teste Lambda criado.
- Teste Alexa (voz) aprovado.
- Log CloudWatch sem erro.

Ponto importante no seu projeto atual: o handler já tenta ler `sceneName`, mas o modelo de interação ainda não define esse slot. Recomendo adicionar esse slot primeiro.  
Se quiser, eu implemento isso agora (slot + samples + mapeamento por nome).

##################################################################################################
No seu projeto, foi isso:

**Bibliotecas Python (runtime da Lambda)**
1. `ask-sdk-core` (com `ask-sdk-model` e `ask-sdk-runtime` transitivas): integra Alexa com seu handler Python.
2. `boto3` (e `botocore`): usado no `utils.py` para recursos AWS (ex.: URL pre-assinada S3).
3. `tuya-iot-py-sdk`: integração principal com Tuya Cloud.
4. `tuya-connector-python`: fallback/integração adicional com Tuya.

**CLIs usadas para conectar/deploy/configurar Lambda**
1. `aws` (AWS CLI): criar/atualizar função, alias, permissões, variáveis, invoke de teste.
2. `ask` (ASK CLI / SMAPI): atualizar manifesto e interaction model da skill Alexa.
3. `pip`: empacotar dependências para deployment package da Lambda.
4. `git`: fluxo de deploy quando a skill está no modo Alexa-hosted.

Observação: em produção, a “conexão Alexa -> Lambda” acontece pelo ARN no `skill.json` + permissão `lambda:InvokeFunction` para `alexa-appkit.amazon.com`.