# Ponto Seguro — Rede Anônima de Apoio Emocional

MVP acadêmico em Python + Flask, preparado para execução no GitHub Codespaces.

## Funcionalidades presentes neste protótipo

- Duas entradas: **Sou Estudante** e **Sou Ouvinte**.
- Identificadores temporários aleatórios; não há formulário de nome, e-mail ou matrícula.
- Fila e pareamento automático entre os dois papéis.
- Chat com atualização automática entre navegadores/dispositivos.
- Verificação no servidor para que cada sessão acesse somente a sala à qual foi vinculada.
- Bloqueio demonstrativo de alguns termos ofensivos.
- Alerta de risco com CVV 188 (ligação gratuita, 24 horas) e link para https://cvv.org.br.
- Exclusão das mensagens e da sala ao encerrar o atendimento.
- Avaliação final anônima e opcional.
- Interface responsiva em tons de azul.

## Como executar no GitHub Codespaces

1. Crie um repositório no GitHub.
2. Extraia o ZIP e envie o conteúdo da pasta `ponto-seguro` para a raiz do repositório (não envie o ZIP fechado).
3. No GitHub, abra **Code → Codespaces → Create codespace on main**.
4. No terminal do Codespaces, execute:

   ```bash
   pip install -r requirements.txt
   python app.py
   ```

5. Abra a aba **Ports**, localize a porta `5000` e clique no endereço encaminhado.
6. Para demonstrar o pareamento, abra esse endereço em duas sessões separadas (por exemplo, janela normal e anônima, ou dois dispositivos). Entre como estudante em uma e ouvinte na outra.

## Estrutura

```text
ponto-seguro/
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── espera.html
│   ├── chat.html
│   ├── avaliacao.html
│   └── erro.html
└── static/
    └── style.css
```

## Atenção: limites e cuidados

Este é um protótipo escolar para demonstração, não um serviço clínico nem um serviço de emergência. O filtro de palavras é simples, não compreende contexto e pode deixar passar mensagens ou gerar alertas indevidos. O alerta automático não substitui avaliação humana, orientação profissional ou protocolo institucional. A equipe deve testar cuidadosamente e combinar supervisão com a instituição antes de qualquer uso real.

O projeto usa identificadores temporários e cookies de sessão, mas isso **não significa anonimato absoluto**: a hospedagem pode processar metadados técnicos, como IP e logs. Não insira informações pessoais em mensagens de teste.

O banco SQLite é temporário em relação à conversa: o histórico da sala é apagado ao encerrar. A tabela de avaliação guarda apenas a resposta escolhida, sem ID de sala ou participante.

**Criptografia:** este pacote ainda não implementa criptografia própria do banco em repouso. Para uso hospedado, configure HTTPS/TLS na plataforma. Não declare criptografia em repouso como concluída. Não publique a chave `SECRET_KEY`; configure-a como segredo/variável de ambiente no ambiente de hospedagem.

Antes de uso real, ainda é necessário revisar o filtro, configurar expiração automática de sessões abandonadas, revisar logs/cookies/HTTPS, estabelecer supervisão e um protocolo de resposta a incidentes.

## Testes de demonstração

1. Abra duas sessões do site e entre como estudante e ouvinte.
2. Envie mensagens fictícias nos dois sentidos.
3. Teste uma ofensa incluída na lista de demonstração e confirme o bloqueio.
4. Teste uma das frases de risco cadastradas e confirme a exibição do CVV 188 e do site.
5. Encerre o atendimento e confirme que o histórico não fica disponível.
6. Responda à avaliação opcional.

Use somente mensagens fictícias na apresentação.
