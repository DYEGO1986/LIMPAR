import sqlite3
from pathlib import Path
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st
from PIL import Image

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "limpar_control.db"
LOGO_PATH = APP_DIR / "assets" / "page-1.png"

st.set_page_config(page_title="Limpar Control", page_icon="📦", layout="wide")

PRIMARY = "#0B6B43"
DARK = "#10231B"
LIGHT = "#F5F8F6"

st.markdown(f"""
<style>
    .stApp {{ background: {LIGHT}; }}
    .block-container {{ padding-top: 1.2rem; }}
    div[data-testid="stMetric"] {{
        background: white; border: 1px solid #E5EFE8; border-radius: 18px;
        padding: 18px; box-shadow: 0 6px 18px rgba(16,35,27,.06);
    }}
    section[data-testid="stSidebar"] {{ background: #ffffff; }}
    .top-card {{
        background: linear-gradient(135deg, {DARK}, {PRIMARY}); color:white;
        padding: 24px; border-radius: 22px; margin-bottom: 18px;
        box-shadow: 0 8px 28px rgba(16,35,27,.18);
    }}
    .badge {{
        display:inline-block; padding: 6px 10px; border-radius:999px;
        background:#E7F5ED; color:{PRIMARY}; font-weight:600; font-size:13px;
    }}
</style>
""", unsafe_allow_html=True)


def connect():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def run(sql, params=()):
    with connect() as con:
        cur = con.cursor()
        cur.execute(sql, params)
        con.commit()
        return cur


def df(sql, params=()):
    with connect() as con:
        return pd.read_sql_query(sql, con, params=params)


def init_db():
    run("""
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sku TEXT UNIQUE,
        nome TEXT,
        categoria TEXT,
        fornecedor TEXT,
        lote TEXT,
        quantidade INTEGER,
        estoque_minimo INTEGER,
        valor_unitario REAL,
        localizacao TEXT,
        imagem_url TEXT,
        data_compra TEXT
    )""")
    run("""
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT,
        representante TEXT,
        cliente TEXT,
        estado TEXT,
        produto TEXT,
        quantidade INTEGER,
        status TEXT,
        observacoes TEXT
    )""")
    run("""
    CREATE TABLE IF NOT EXISTS ordens_compra (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data_emissao TEXT,
        produto TEXT,
        fornecedor TEXT,
        quantidade INTEGER,
        valor_unitario REAL,
        previsao_entrega TEXT,
        status TEXT,
        observacoes TEXT
    )""")
    run("""
    CREATE TABLE IF NOT EXISTS fornecedores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        contato TEXT,
        telefone TEXT,
        email TEXT,
        cidade TEXT,
        observacoes TEXT
    )""")

    if df("SELECT COUNT(*) AS total FROM produtos").iloc[0]["total"] == 0:
        sample_produtos = [
            ("LMP-001", "Kit Limpeza Premium", "Produto", "Fornecedor Alpha", "LT-2026-01", 220, 50, 89.90, "Rua A / Prateleira 1", "", "2026-05-20"),
            ("LMP-002", "Microfibra Profissional", "Insumo", "Têxtil Brasil", "LT-2026-02", 900, 200, 6.50, "Rua B / Caixa 4", "", "2026-05-14"),
            ("LMP-003", "Produto Desengraxante", "Químico", "Química Norte", "LT-2026-03", 38, 60, 42.00, "Rua C / Área Química", "", "2026-05-30"),
        ]
        for row in sample_produtos:
            run("""INSERT INTO produtos (sku,nome,categoria,fornecedor,lote,quantidade,estoque_minimo,valor_unitario,localizacao,imagem_url,data_compra)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""", row)

    if df("SELECT COUNT(*) AS total FROM pedidos").iloc[0]["total"] == 0:
        sample_pedidos = [
            ("2026-06-01", "Carlos - NE", "Hyundai Recife", "PE", "Kit Limpeza Premium", 12, "Recebido", "Pedido inicial"),
            ("2026-06-03", "Mariana - SE", "Grupo SP Motors", "SP", "Microfibra Profissional", 80, "Em separação", "Urgente"),
            ("2026-06-05", "João - Sul", "Auto Prime", "PR", "Produto Desengraxante", 20, "Enviado", "Reposição"),
        ]
        for row in sample_pedidos:
            run("""INSERT INTO pedidos (data,representante,cliente,estado,produto,quantidade,status,observacoes)
                   VALUES (?,?,?,?,?,?,?,?)""", row)

    if df("SELECT COUNT(*) AS total FROM fornecedores").iloc[0]["total"] == 0:
        for row in [
            ("Fornecedor Alpha", "Rafael", "(81) 99999-0000", "compras@alpha.com", "Recife", "Fornecedor principal"),
            ("Têxtil Brasil", "Ana", "(11) 98888-0000", "vendas@textilbrasil.com", "São Paulo", "Microfibra"),
            ("Química Norte", "Bruno", "(85) 97777-0000", "comercial@qnorte.com", "Fortaleza", "Produtos químicos"),
        ]:
            run("""INSERT INTO fornecedores (nome,contato,telefone,email,cidade,observacoes) VALUES (?,?,?,?,?,?)""", row)


def header():
    col1, col2 = st.columns([1, 5])
    with col1:
        if LOGO_PATH.exists():
            st.image(Image.open(LOGO_PATH), use_container_width=True)
    with col2:
        st.markdown("""
        <div class="top-card">
            <h1 style="margin:0;">Limpar Control</h1>
            <p style="margin:6px 0 0 0; opacity:.92;">Pedidos, estoque, compras e visão executiva em uma única plataforma.</p>
        </div>
        """, unsafe_allow_html=True)


def dashboard():
    produtos = df("SELECT *, quantidade * valor_unitario AS valor_total FROM produtos")
    pedidos = df("SELECT * FROM pedidos")
    ocs = df("SELECT *, quantidade * valor_unitario AS valor_total FROM ordens_compra")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pedidos", len(pedidos))
    c2.metric("Itens em estoque", int(produtos["quantidade"].sum()) if not produtos.empty else 0)
    c3.metric("Valor do estoque", f"R$ {produtos['valor_total'].sum():,.2f}".replace(',', 'X').replace('.', ',').replace('X','.'))
    c4.metric("OCs abertas", int((ocs["status"].isin(["Aberta", "Aprovada"])).sum()) if not ocs.empty else 0)

    st.subheader("Visão executiva")
    col1, col2 = st.columns(2)
    with col1:
        if not pedidos.empty:
            fig = px.bar(pedidos.groupby("representante", as_index=False)["quantidade"].sum(), x="representante", y="quantidade", title="Pedidos por representante")
            st.plotly_chart(fig, use_container_width=True)
    with col2:
        if not produtos.empty:
            estoque_status = produtos.assign(status=produtos.apply(lambda r: "Baixo" if r.quantidade <= r.estoque_minimo else "OK", axis=1))
            fig = px.pie(estoque_status, names="status", title="Status do estoque")
            st.plotly_chart(fig, use_container_width=True)

    baixos = produtos[produtos["quantidade"] <= produtos["estoque_minimo"]]
    if not baixos.empty:
        st.warning("Produtos com estoque baixo")
        st.dataframe(baixos[["sku", "nome", "quantidade", "estoque_minimo", "fornecedor"]], use_container_width=True, hide_index=True)


def pedidos_page():
    st.subheader("Pedidos dos Representantes")
    produtos = df("SELECT nome FROM produtos ORDER BY nome")
    with st.expander("Novo pedido", expanded=True):
        with st.form("novo_pedido"):
            c1, c2, c3 = st.columns(3)
            representante = c1.text_input("Representante")
            cliente = c2.text_input("Cliente / Concessionária")
            estado = c3.text_input("Estado", max_chars=2)
            produto = st.selectbox("Produto", produtos["nome"].tolist() if not produtos.empty else [])
            quantidade = st.number_input("Quantidade", min_value=1, step=1)
            observacoes = st.text_area("Observações")
            salvar = st.form_submit_button("Salvar pedido")
            if salvar:
                run("""INSERT INTO pedidos (data,representante,cliente,estado,produto,quantidade,status,observacoes)
                       VALUES (?,?,?,?,?,?,?,?)""", (str(date.today()), representante, cliente, estado.upper(), produto, quantidade, "Recebido", observacoes))
                st.success("Pedido registrado.")
                st.rerun()

    pedidos = df("SELECT * FROM pedidos ORDER BY id DESC")
    st.dataframe(pedidos, use_container_width=True, hide_index=True)

    st.markdown("### Atualizar status")
    if not pedidos.empty:
        pid = st.selectbox("Pedido", pedidos["id"].tolist())
        status = st.selectbox("Novo status", ["Recebido", "Em separação", "Enviado", "Entregue", "Cancelado"])
        if st.button("Atualizar pedido"):
            run("UPDATE pedidos SET status=? WHERE id=?", (status, pid))
            st.success("Status atualizado.")
            st.rerun()


def estoque_page():
    st.subheader("Controle de Estoque")
    with st.expander("Cadastrar produto / lote", expanded=True):
        with st.form("novo_produto"):
            c1, c2, c3 = st.columns(3)
            sku = c1.text_input("SKU / Código")
            nome = c2.text_input("Produto")
            categoria = c3.text_input("Categoria")
            fornecedor = c1.text_input("Fornecedor")
            lote = c2.text_input("Lote")
            localizacao = c3.text_input("Localização no estoque")
            quantidade = c1.number_input("Quantidade", min_value=0, step=1)
            estoque_minimo = c2.number_input("Estoque mínimo", min_value=0, step=1)
            valor_unitario = c3.number_input("Valor unitário", min_value=0.0, step=0.01)
            imagem_url = st.text_input("URL da imagem do produto")
            data_compra = st.date_input("Data da compra", value=date.today())
            if st.form_submit_button("Salvar produto"):
                try:
                    run("""INSERT INTO produtos (sku,nome,categoria,fornecedor,lote,quantidade,estoque_minimo,valor_unitario,localizacao,imagem_url,data_compra)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?)""", (sku, nome, categoria, fornecedor, lote, quantidade, estoque_minimo, valor_unitario, localizacao, imagem_url, str(data_compra)))
                    st.success("Produto cadastrado.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("SKU já cadastrado.")

    produtos = df("SELECT *, quantidade * valor_unitario AS valor_total FROM produtos ORDER BY nome")
    st.dataframe(produtos, use_container_width=True, hide_index=True)

    st.markdown("### Movimentar estoque")
    if not produtos.empty:
        produto_id = st.selectbox("Produto", produtos["id"].tolist(), format_func=lambda x: produtos.loc[produtos.id == x, "nome"].iloc[0])
        tipo = st.radio("Tipo", ["Entrada", "Saída"], horizontal=True)
        qtd = st.number_input("Quantidade da movimentação", min_value=1, step=1)
        if st.button("Aplicar movimentação"):
            sinal = 1 if tipo == "Entrada" else -1
            atual = int(produtos.loc[produtos.id == produto_id, "quantidade"].iloc[0])
            novo = max(0, atual + sinal * int(qtd))
            run("UPDATE produtos SET quantidade=? WHERE id=?", (novo, produto_id))
            st.success("Estoque atualizado.")
            st.rerun()


def compras_page():
    st.subheader("Ordens de Compra")
    produtos = df("SELECT nome, fornecedor, valor_unitario FROM produtos ORDER BY nome")
    with st.expander("Nova ordem de compra", expanded=True):
        with st.form("nova_oc"):
            produto = st.selectbox("Produto / insumo", produtos["nome"].tolist() if not produtos.empty else [])
            fornecedor = st.text_input("Fornecedor")
            c1, c2, c3 = st.columns(3)
            quantidade = c1.number_input("Quantidade", min_value=1, step=1)
            valor_unitario = c2.number_input("Valor unitário", min_value=0.0, step=0.01)
            previsao = c3.date_input("Previsão de entrega")
            status = st.selectbox("Status", ["Aberta", "Aprovada", "Comprada", "Recebida", "Cancelada"])
            observacoes = st.text_area("Observações")
            if st.form_submit_button("Gerar ordem de compra"):
                run("""INSERT INTO ordens_compra (data_emissao,produto,fornecedor,quantidade,valor_unitario,previsao_entrega,status,observacoes)
                       VALUES (?,?,?,?,?,?,?,?)""", (str(date.today()), produto, fornecedor, quantidade, valor_unitario, str(previsao), status, observacoes))
                st.success("Ordem de compra criada.")
                st.rerun()

    ocs = df("SELECT *, quantidade * valor_unitario AS valor_total FROM ordens_compra ORDER BY id DESC")
    st.dataframe(ocs, use_container_width=True, hide_index=True)


def fornecedores_page():
    st.subheader("Fornecedores")
    with st.form("novo_fornecedor"):
        c1, c2, c3 = st.columns(3)
        nome = c1.text_input("Fornecedor")
        contato = c2.text_input("Contato")
        telefone = c3.text_input("Telefone")
        email = c1.text_input("E-mail")
        cidade = c2.text_input("Cidade")
        observacoes = st.text_area("Observações")
        if st.form_submit_button("Salvar fornecedor"):
            run("INSERT INTO fornecedores (nome,contato,telefone,email,cidade,observacoes) VALUES (?,?,?,?,?,?)", (nome, contato, telefone, email, cidade, observacoes))
            st.success("Fornecedor salvo.")
            st.rerun()
    st.dataframe(df("SELECT * FROM fornecedores ORDER BY nome"), use_container_width=True, hide_index=True)


def export_page():
    st.subheader("Exportação de dados")
    st.write("Baixe as bases em CSV para auditoria, backup ou integração com ERP.")
    for name, query in {
        "pedidos.csv": "SELECT * FROM pedidos",
        "estoque.csv": "SELECT *, quantidade * valor_unitario AS valor_total FROM produtos",
        "ordens_compra.csv": "SELECT *, quantidade * valor_unitario AS valor_total FROM ordens_compra",
        "fornecedores.csv": "SELECT * FROM fornecedores",
    }.items():
        data = df(query).to_csv(index=False).encode("utf-8-sig")
        st.download_button(f"Baixar {name}", data, name, "text/csv")


init_db()

with st.sidebar:
    if LOGO_PATH.exists():
        st.image(Image.open(LOGO_PATH), use_container_width=True)
    st.markdown("### Acesso")
    perfil = st.selectbox("Perfil", ["CEO / Diretoria", "Operação / Estoque", "Representante"])
    st.caption("Protótipo V1 - controle local")
    menu = st.radio("Menu", ["Dashboard", "Pedidos", "Estoque", "Ordens de Compra", "Fornecedores", "Exportar"])

header()
st.markdown(f'<span class="badge">Perfil: {perfil}</span>', unsafe_allow_html=True)

if menu == "Dashboard":
    dashboard()
elif menu == "Pedidos":
    pedidos_page()
elif menu == "Estoque":
    estoque_page()
elif menu == "Ordens de Compra":
    compras_page()
elif menu == "Fornecedores":
    fornecedores_page()
elif menu == "Exportar":
    export_page()
