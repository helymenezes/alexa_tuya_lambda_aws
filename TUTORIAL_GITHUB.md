# Tutorial: enviar projeto novo ao GitHub, atualizar e fazer merge

## 1) Pre-requisitos

- Ter `git` instalado: `git --version`
- Ter conta no GitHub
- Estar dentro da pasta do projeto no terminal

## 2) Enviar um projeto novo para um repositorio no GitHub

### 2.1 Criar o repositorio no GitHub

1. Acesse `https://github.com/new`
2. Defina o nome do repositorio (exemplo: `meu-projeto`)
3. Escolha `Public` ou `Private`
4. Clique em `Create repository`
5. Copie a URL do repositorio (HTTPS), por exemplo:
   - `https://github.com/seu-usuario/meu-projeto.git`

### 2.2 Inicializar e enviar o projeto local

No terminal, dentro da pasta do projeto:

```bash
git init
git add .
git commit -m "feat: versao inicial do projeto"
git branch -M main
git remote add origin https://github.com/seu-usuario/meu-projeto.git
git push -u origin main
```

Se o repositorio remoto ja tinha algum arquivo (ex.: `README` criado no GitHub), rode antes:

```bash
git pull origin main --allow-unrelated-histories
git push -u origin main
```

## 3) Como atualizar o projeto (dia a dia)

Fluxo recomendado: trabalhar em branch de feature.

### 3.1 Sincronizar a `main` local

```bash
git checkout main
git pull origin main
```

### 3.2 Criar branch de trabalho

```bash
git checkout -b feature/nova-funcionalidade
```

### 3.3 Fazer alteracoes e subir para o GitHub

```bash
git add .
git commit -m "feat: adiciona nova funcionalidade X"
git push -u origin feature/nova-funcionalidade
```

## 4) Como fazer merge (via Pull Request no GitHub)

1. No GitHub, abra o repositorio
2. Clique em `Compare & pull request` da branch enviada
3. Confira:
   - `base`: `main`
   - `compare`: `feature/nova-funcionalidade`
4. Adicione titulo e descricao
5. Clique em `Create pull request`
6. Apos revisao/aprovacao, clique em `Merge pull request`
7. Clique em `Confirm merge`
8. (Opcional) Delete a branch remota

## 5) Atualizar local depois do merge

```bash
git checkout main
git pull origin main
git branch -d feature/nova-funcionalidade
```

Se quiser remover tambem a branch remota manualmente:

```bash
git push origin --delete feature/nova-funcionalidade
```

## 6) Resolver conflitos de merge (resumo rapido)

Quando houver conflito:

```bash
git checkout main
git pull origin main
git checkout feature/nova-funcionalidade
git merge main
```

1. Edite os arquivos com conflito
2. Remova os marcadores `<<<<<<<`, `=======`, `>>>>>>>`
3. Salve os arquivos e rode:

```bash
git add .
git commit -m "fix: resolve conflitos com main"
git push
```

Depois, finalize o merge pela Pull Request.

## 7) Comandos uteis

- Ver status: `git status`
- Ver historico resumido: `git log --oneline --graph --decorate`
- Ver branches: `git branch -a`
- Trocar branch: `git checkout nome-da-branch`
