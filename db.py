# db.py — Módulo central de conexão com o banco de dados.
# Todo arquivo do projeto que precisar de dados vai importar só este módulo.

# mysql.connector é a biblioteca que permite o Python se comunicar com o MySQL.
import mysql.connector
from mysql.connector import Error, pooling

# os serve para trabalhar com arquivos de forma independente do sistema operacional.
import os

# Configurações de conexão centralizadas aqui.
# Se precisar mudar host, usuário ou senha, basta alterar neste único lugar.
_DB_PARAMS = {
    # Endereço do servidor MySQL (localhost = mesma máquina).
    'host': 'localhost',

    # Usuário do banco de dados criado na instalação.
    'user': 'root',

    # Senha do MySQL. Ajuste aqui se a sua senha for diferente.
    'password': '',

    # Nome do banco que criamos no schema.sql.
    'database': 'restaurante_gestor',

    # Garante que textos com acentos sejam lidos e gravados corretamente.
    'charset': 'utf8mb4'
}

# Pool de conexões: ao invés de abrir e fechar uma conexão a cada operação,
# mantemos um grupo de conexões reutilizáveis. Isso melhora a performance.
_pool = None


def iniciar_bd():
    """
    Cria o pool de conexões com o banco de dados.
    Esta função é chamada uma única vez quando o app.py inicia.
    """
    global _pool

    try:
        _pool = pooling.MySQLConnectionPool(
            pool_name='restaurante_pool',
            # Quantas conexões simultâneas podem existir no pool.
            pool_size=5,
            pool_reset_session=True,
            **_DB_PARAMS
        )
        print('✅ Conexão com o banco de dados iniciada com sucesso.')
    except Error as erro:
        # Se der erro na conexão, mostra a mensagem mas não trava o servidor.
        print(f'❌ Erro ao conectar com o banco: {erro}')


def _get_conexao():
    """
    Pega uma conexão disponível do pool.
    Uso interno — não chame essa função diretamente nas rotas.
    """
    if _pool is None:
        raise Exception('Pool de conexões não foi inicializado. Chame iniciar_bd() primeiro.')
    return _pool.get_connection()


def execute_query(sql, params=None, fetch=False):
    """
    Executa um comando SQL no banco de dados.

    Parâmetros:
        sql    — o comando SQL a executar (ex: SELECT, INSERT, UPDATE, DELETE).
        params — tupla com os valores a substituir nos %s do SQL (evita SQL Injection).
        fetch  — True para SELECT (retorna lista), False para INSERT/UPDATE/DELETE.

    Retorna:
        Lista de dicionários se fetch=True, ou None se fetch=False.
    """
    conexao = None
    cursor  = None

    try:
        conexao = _get_conexao()

        # dictionary=True faz o cursor retornar dicionários ao invés de tuplas.
        # Com isso, posso acessar coluna['nome'] no template em vez de coluna[0].
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(sql, params or ())

        if fetch:
            # Busco todos os registros que correspondem ao SQL.
            return cursor.fetchall()
        else:
            # Confirmo a operação no banco (obrigatório para INSERT/UPDATE/DELETE).
            conexao.commit()
            return None

    except Error as erro:
        # Se der qualquer erro de banco, repasso para quem chamou a função.
        raise erro

    finally:
        # Sempre fecho cursor e devolvo a conexão pro pool, mesmo se der erro.
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()


def execute_one(sql, params=None):
    """
    Executa um SELECT e retorna apenas o primeiro resultado encontrado.

    Útil para buscar um único registro pelo id, verificar se algo já existe, etc.
    Retorna None se nenhum registro for encontrado.
    """
    conexao = None
    cursor  = None

    try:
        conexao = _get_conexao()
        cursor  = conexao.cursor(dictionary=True)
        cursor.execute(sql, params or ())

        # fetchone retorna só o primeiro registro, ou None se não houver nenhum.
        return cursor.fetchone()

    except Error as erro:
        raise erro

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()
