# Fluxo diário de adesão

O painel usa as abas `Visitas adesão` e `Planilha envio light` de `base_visitas_acompanhamento.xlsx`. O script `atualizar_painel.py` lê a planilha salva e incorpora os dados ao HTML. O navegador e o Streamlit exibem esse HTML, com os filtros funcionando no navegador.

## Atualizar e abrir no Windows

Com Python 3.13 instalado, execute os comandos abaixo uma vez no PowerShell, na pasta do projeto.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Salve `base_visitas_acompanhamento.xlsx` na pasta do projeto. Execute `Atualizar painel.cmd` e abra `fluxo-diario-de-adesao.html` no navegador. Após cada alteração no Excel, salve a planilha, execute o atualizador e recarregue a página.

Execute o comando abaixo para abrir o painel pelo Streamlit localmente.

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

## Publicar no GitHub e no Streamlit Community Cloud

1. Crie um repositório **privado** no GitHub. Envie os arquivos da lista abaixo. Em uploads pelo navegador, selecione apenas os arquivos da lista, pois o GitHub recebe todos os arquivos que você selecionar.
2. No [Streamlit Community Cloud](https://share.streamlit.io/), conecte a conta do GitHub, autorize o acesso ao repositório privado e clique em **Create app**. Selecione o repositório, a branch e `streamlit_app.py` como **Main file path**. Em **Advanced settings**, selecione Python 3.13 e faça o deploy.
3. Nas configurações de compartilhamento do Streamlit, confira se o app está **privado** e conceda acesso às pessoas autorizadas.
4. Para atualizar o app, gere o HTML novamente no Windows e envie a nova versão de `fluxo-diario-de-adesao.html` para a mesma branch. O Streamlit acompanha as alterações no repositório.

### Arquivos para enviar ao GitHub

- `.gitignore`
- `Atualizar painel.cmd`
- `atualizar_painel.py`
- `fluxo-diario-de-adesao.html`
- `README.md`
- `requirements.txt`
- `streamlit_app.py`

A planilha bruta contém campos de CPF, endereço e contato. Mantenha-a na pasta local. O `.gitignore` exclui essa planilha do fluxo normal do Git. O HTML incorpora registros operacionais por visita, com datas, áreas e identificadores internos do painel. Restrinja o acesso ao repositório e ao aplicativo publicado.
