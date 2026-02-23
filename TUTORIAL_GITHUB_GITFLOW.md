# Tutorial GitHub com fluxo `main` + `develop` (Git Flow simplificado)

## 1) Modelo de branches

- `main`: codigo em producao (sempre estavel)
- `develop`: integracao de features para a proxima versao
- `feature/*`: desenvolvimento de funcionalidades
- `release/*`: preparacao de versao
- `hotfix/*`: correcao urgente em producao

## 2) Subir projeto novo e preparar `develop`

### 2.1 Criar repositorio no GitHub

1. Acesse `https://github.com/new`
2. Crie o repositorio e copie a URL HTTPS

### 2.2 Inicializar projeto local e enviar `main`

```bash
git init
git add .
git commit -m "feat: versao inicial"
git branch -M main
git remote add origin https://github.com/seu-usuario/seu-repo.git
git push -u origin main
```

### 2.3 Criar e enviar branch `develop`

```bash
git checkout -b develop
git push -u origin develop
```

## 3) Fluxo diario de desenvolvimento

### 3.1 Comecar uma feature

```bash
git checkout develop
git pull origin develop
git checkout -b feature/nome-da-feature
```

### 3.2 Trabalhar e subir alteracoes

```bash
git add .
git commit -m "feat: implementa nome da feature"
git push -u origin feature/nome-da-feature
```

### 3.3 Merge da feature

1. Abrir Pull Request `feature/nome-da-feature` -> `develop`
2. Revisar e fazer merge no GitHub
3. Atualizar local:

```bash
git checkout develop
git pull origin develop
git branch -d feature/nome-da-feature
git push origin --delete feature/nome-da-feature
```

## 4) Fluxo de release (publicar versao)

### 4.1 Criar branch de release a partir de `develop`

```bash
git checkout develop
git pull origin develop
git checkout -b release/1.0.0
git push -u origin release/1.0.0
```

### 4.2 Finalizar release

1. Ajustar versao/changelog na `release/1.0.0`
2. Abrir Pull Request `release/1.0.0` -> `main` e fazer merge
3. Criar tag de versao em `main`:

```bash
git checkout main
git pull origin main
git tag -a v1.0.0 -m "release v1.0.0"
git push origin v1.0.0
```

4. Sincronizar `develop` com o que entrou em `main`:
   - Abrir Pull Request `release/1.0.0` -> `develop` e fazer merge
   - Ou merge local:

```bash
git checkout develop
git pull origin develop
git merge main
git push origin develop
```

5. Limpar branch de release:

```bash
git branch -d release/1.0.0
git push origin --delete release/1.0.0
```

## 5) Fluxo de hotfix (correcao urgente em producao)

### 5.1 Criar hotfix a partir de `main`

```bash
git checkout main
git pull origin main
git checkout -b hotfix/corrige-bug-critico
```

### 5.2 Corrigir e publicar

```bash
git add .
git commit -m "fix: corrige bug critico"
git push -u origin hotfix/corrige-bug-critico
```

1. Abrir Pull Request `hotfix/corrige-bug-critico` -> `main` e fazer merge
2. Gerar tag de correcao (ex.: `v1.0.1`):

```bash
git checkout main
git pull origin main
git tag -a v1.0.1 -m "hotfix v1.0.1"
git push origin v1.0.1
```

3. Levar a mesma correcao para `develop`:
   - Pull Request `hotfix/corrige-bug-critico` -> `develop`
   - Ou merge local:

```bash
git checkout develop
git pull origin develop
git merge hotfix/corrige-bug-critico
git push origin develop
```

4. Limpar branch hotfix:

```bash
git branch -d hotfix/corrige-bug-critico
git push origin --delete hotfix/corrige-bug-critico
```

## 6) Boas praticas recomendadas

- Proteger `main` e `develop` no GitHub (Branch protection rules)
- Exigir Pull Request para merge (evitar push direto)
- Exigir CI passando antes do merge
- Padronizar mensagens de commit (`feat`, `fix`, `chore`, etc.)

