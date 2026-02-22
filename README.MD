# Age Encrypt

Interface web para criptografar e descriptografar arquivos usando [age](https://github.com/FiloSottile/age).

## Pré-requisitos

- Python 3.9+
- [`age`](https://github.com/FiloSottile/age/releases) instalado e disponível no PATH

---

## Instalação

```bash
pip install -r requirements.txt
```

---

## Rodando

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Acesse `http://localhost:8000` no navegador.

---

## Gerando seu par de chaves

```bash
age-keygen -o chave.txt
```

O arquivo `chave.txt` terá o seguinte formato:

```
# created: 2024-01-01T00:00:00-03:00
# public key: age1abc123...
AGE-SECRET-KEY-1XYZ...
```

- **Chave pública** (`age1...`) — compartilhe com quem vai criptografar arquivos para você
- **Chave privada** (`AGE-SECRET-KEY-1...`) — guarde com segurança, nunca compartilhe

---

## Como usar

### Criptografar

1. Acesse a seção **Criptografar Arquivo**
2. Selecione o arquivo desejado
3. Cole a **chave pública** (`age1...`) no campo Recipient
4. Clique em **Criptografar e Baixar .age**

### Descriptografar

1. Acesse a seção **Descriptografar Arquivo**
2. Selecione o arquivo `.age`
3. Cole sua **chave privada** (`AGE-SECRET-KEY-1...`) no campo Identity
4. Clique em **Descriptografar e Baixar**

### Criptografando pastas

Compacte a pasta antes de enviar:

```bash
tar -czf pasta.tar.gz /caminho/para/pasta
```

Depois envie o `.tar.gz` para criptografar normalmente.

---

## Limites

| Item | Valor |
|---|---|
| Tamanho máximo por arquivo | 500 MB |
| Formatos aceitos | Qualquer arquivo |

---

## Segurança

- A chave privada **nunca é gravada em disco** — é passada diretamente ao processo via stdin
- Os arquivos temporários são deletados imediatamente após o download
- Nenhum arquivo é armazenado no servidor