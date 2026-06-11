# app.py — Arquivo principal do RestauranteGestor.
# Aqui ficam todas as rotas (URLs) do sistema e a lógica de cada uma delas.

# Importo as funções do Flask que vou usar ao longo do projeto.
# - render_template: renderiza um arquivo HTML da pasta templates
# - redirect: redireciona o usuário para outra URL
# - url_for: gera a URL de uma rota pelo nome da função
# - request: lê os dados enviados pelo formulário (POST)
# - flash: exibe mensagens temporárias de sucesso ou erro
# - session: armazena dados do usuário logado entre requisições
from flask import Flask, render_template, redirect, url_for, request, flash, session

# werkzeug já vem junto com o Flask.
# generate_password_hash transforma a senha em texto embaralhado antes de salvar.
# check_password_hash verifica se a senha digitada corresponde ao hash salvo.
from werkzeug.security import generate_password_hash, check_password_hash

# Importo as funções do meu módulo de banco de dados.
from db import iniciar_bd, execute_query, execute_one

# Crio a instância principal da aplicação Flask.
app = Flask(__name__)

# secret_key é obrigatória para usar flash messages e sessões.
# Ela assina os cookies para evitar que sejam falsificados.
# Em produção, use uma chave longa e aleatória. Nunca compartilhe!
app.secret_key = 'restaurante_gestor_2025_chave_secreta'

# Inicio o pool de conexões com o banco assim que o app carrega.
iniciar_bd()


# ─────────────────────────────────────────────────────────────────────────────
# Context Processor
# Injeta variáveis disponíveis em todos os templates automaticamente.
# ─────────────────────────────────────────────────────────────────────────────

@app.context_processor
def injetar_usuario():
    """
    Disponibiliza o usuário logado em todos os templates.
    Se não houver ninguém logado, usuario_logado será None.
    """
    # Busco o id do usuário guardado na sessão (colocado no login).
    usuario_id = session.get('usuario_id')
    usuario_logado = None

    if usuario_id:
        # Se tiver sessão ativa, busco os dados do usuário no banco.
        usuario_logado = execute_one(
            'SELECT id_usuario, nome, email FROM usuarios WHERE id_usuario = %s',
            (usuario_id,)
        )

    return dict(usuario_logado=usuario_logado)


# ─────────────────────────────────────────────────────────────────────────────
# Rotas Públicas — acessíveis sem login
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """Página inicial pública do RestauranteGestor."""
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Página de login.
    GET: exibe o formulário de login.
    POST: processa as credenciais e inicia a sessão se estiverem corretas.
    """
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        senha = request.form.get('senha', '').strip()

        # Busco o usuário pelo email cadastrado.
        usuario = execute_one(
            'SELECT * FROM usuarios WHERE email = %s AND status = %s',
            (email, 'Ativo')
        )

        # Verifico se o usuário existe e se a senha confere com o hash salvo.
        if usuario and check_password_hash(usuario['senha'], senha):
            # Guardo o id e nome do usuário na sessão para manter o login.
            session['usuario_id'] = usuario['id_usuario']
            session['usuario_nome'] = usuario['nome']
            flash(f'Bem-vindo, <b>{usuario["nome"]}</b>!', 'success')
            return redirect(url_for('home'))

        # Se email ou senha estiverem errados, aviso o usuário.
        flash('E-mail ou senha incorretos.', 'danger')

    return render_template('auth/login.html')


@app.route('/logout')
def logout():
    """Remove os dados da sessão e redireciona para a tela de login."""
    session.clear()
    flash('Você saiu do sistema.', 'info')
    return redirect(url_for('login'))


@app.route('/cadastro')
def cadastro():
    """Página de cadastro público (exibida mas sem funcionalidade de POST nesta versão)."""
    return render_template('auth/register.html')


@app.route('/recuperar-senha')
def recuperar_senha():
    """Página de recuperação de senha (layout estático)."""
    return render_template('auth/forgot_password.html')


# ─────────────────────────────────────────────────────────────────────────────
# Dashboard — painel interno
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/home')
def home():
    """
    Página inicial do painel com as estatísticas gerais do sistema.
    Busco a contagem de cada tabela para exibir nos cards.
    """
    # Conto quantos registros existem em cada tabela para mostrar no painel.
    total_usuarios = execute_one('SELECT COUNT(*) AS total FROM usuarios')
    total_funcoes  = execute_one('SELECT COUNT(*) AS total FROM funcoes')
    total_cardapio = execute_one('SELECT COUNT(*) AS total FROM cardapio')
    total_pedidos  = execute_one('SELECT COUNT(*) AS total FROM pedidos')

    # Busco os pedidos mais recentes para exibir na tabela da home.
    pedidos_recentes = execute_query(
        '''SELECT p.id_pedido, p.mesa, p.cliente, p.total, p.status, p.criado_em
           FROM pedidos p
           ORDER BY p.criado_em DESC
           LIMIT 5''',
        fetch=True
    )

    return render_template(
        'dashboard/home.html',
        total_usuarios=total_usuarios['total'] if total_usuarios else 0,
        total_funcoes=total_funcoes['total']   if total_funcoes  else 0,
        total_cardapio=total_cardapio['total'] if total_cardapio else 0,
        total_pedidos=total_pedidos['total']   if total_pedidos  else 0,
        pedidos_recentes=pedidos_recentes or []
    )


# ─────────────────────────────────────────────────────────────────────────────
# Funções — CRUD completo
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/funcoes/listar')
def funcoes_listar():
    """Busca todas as funções cadastradas e envia para o template de listagem."""
    sql = '''
        SELECT
            id_funcao,
            nome,
            status,
            descricao,
            gerenciar_funcoes,
            gerenciar_usuarios,
            gerenciar_cardapio,
            gerenciar_pedidos,
            criado_em,
            alterado_em
        FROM funcoes
        ORDER BY id_funcao DESC
    '''
    # execute_query com fetch=True retorna uma lista de dicionários.
    lista_dados = execute_query(sql, fetch=True)
    return render_template('dashboard/funcoes/listar.html', dados=lista_dados)


@app.route('/funcoes/cadastrar', methods=['GET', 'POST'])
def funcoes_cadastrar():
    """
    Cadastro de nova função.
    GET: exibe o formulário vazio.
    POST: lê os dados, valida e salva no banco.
    """
    if request.method == 'POST':

        # Leio os campos enviados pelo formulário e removo espaços extras.
        nome      = request.form.get('nome', '').strip()
        status    = request.form.get('status', 'Ativo')
        descricao = request.form.get('descricao', '').strip()

        # Checkboxes: se o checkbox está marcado, o campo aparece no form.
        # Se não estiver marcado, get() retorna None, então guardamos 0.
        gerenciar_funcoes   = 1 if request.form.get('gerenciar_funcoes')   else 0
        gerenciar_usuarios  = 1 if request.form.get('gerenciar_usuarios')  else 0
        gerenciar_cardapio  = 1 if request.form.get('gerenciar_cardapio')  else 0
        gerenciar_pedidos   = 1 if request.form.get('gerenciar_pedidos')   else 0

        # Validação: o nome é obrigatório.
        if not nome:
            flash('O campo <b>Nome</b> é obrigatório.', 'danger')
            return redirect(url_for('funcoes_cadastrar'))

        try:
            sql = '''
                INSERT INTO funcoes
                    (nome, status, descricao,
                     gerenciar_funcoes, gerenciar_usuarios,
                     gerenciar_cardapio, gerenciar_pedidos)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            '''
            dados = (nome, status, descricao,
                     gerenciar_funcoes, gerenciar_usuarios,
                     gerenciar_cardapio, gerenciar_pedidos)
            execute_query(sql, dados)
            flash(f'Função <b>{nome}</b> cadastrada com sucesso!', 'success')
            return redirect(url_for('funcoes_listar'))

        except Exception as e:
            flash(f'Erro ao cadastrar função: {e}', 'danger')
            return redirect(url_for('funcoes_cadastrar'))

    # Se for GET, apenas exibo o formulário vazio.
    return render_template('dashboard/funcoes/form.html',
                           titulo='Cadastrar Função', modo='cadastrar', item=None)


@app.route('/funcoes/visualizar/<int:id>')
def funcoes_visualizar(id):
    """Busca uma função pelo id e exibe os detalhes na tela de visualização."""
    item = execute_one('SELECT * FROM funcoes WHERE id_funcao = %s', (id,))

    if not item:
        flash('Função não encontrada.', 'danger')
        return redirect(url_for('funcoes_listar'))

    return render_template('dashboard/funcoes/visualizar.html', item=item)


@app.route('/funcoes/alterar/<int:id>', methods=['GET', 'POST'])
def funcoes_alterar(id):
    """
    Alteração de função existente.
    GET: busca os dados atuais e pré-preenche o formulário.
    POST: aplica as alterações no banco.
    """
    if request.method == 'POST':
        nome                = request.form.get('nome', '').strip()
        status              = request.form.get('status', 'Ativo')
        descricao           = request.form.get('descricao', '').strip()
        gerenciar_funcoes   = 1 if request.form.get('gerenciar_funcoes')   else 0
        gerenciar_usuarios  = 1 if request.form.get('gerenciar_usuarios')  else 0
        gerenciar_cardapio  = 1 if request.form.get('gerenciar_cardapio')  else 0
        gerenciar_pedidos   = 1 if request.form.get('gerenciar_pedidos')   else 0

        if not nome:
            flash('O campo <b>Nome</b> é obrigatório.', 'danger')
            return redirect(url_for('funcoes_alterar', id=id))

        try:
            sql = '''
                UPDATE funcoes SET
                    nome               = %s,
                    status             = %s,
                    descricao          = %s,
                    gerenciar_funcoes  = %s,
                    gerenciar_usuarios = %s,
                    gerenciar_cardapio = %s,
                    gerenciar_pedidos  = %s
                WHERE id_funcao = %s
            '''
            # A tupla termina com o id para o WHERE da query.
            dados = (nome, status, descricao,
                     gerenciar_funcoes, gerenciar_usuarios,
                     gerenciar_cardapio, gerenciar_pedidos, id)
            execute_query(sql, dados)
            flash(f'Função <b>{nome}</b> alterada com sucesso!', 'success')
            return redirect(url_for('funcoes_listar'))

        except Exception as e:
            flash(f'Erro ao alterar função: {e}', 'danger')
            return redirect(url_for('funcoes_alterar', id=id))

    # Se for GET, busco os dados atuais para preencher o formulário.
    item = execute_one('SELECT * FROM funcoes WHERE id_funcao = %s', (id,))

    if not item:
        flash('Função não encontrada.', 'danger')
        return redirect(url_for('funcoes_listar'))

    return render_template('dashboard/funcoes/form.html',
                           titulo='Alterar Função', modo='alterar', item=item)


@app.route('/funcoes/excluir/<int:id>', methods=['POST'])
def funcoes_excluir(id):
    """
    Exclui uma função do banco de dados.
    Só aceita POST para evitar exclusão acidental por URL direta no navegador.
    """
    try:
        execute_query('DELETE FROM funcoes WHERE id_funcao = %s', (id,))
        flash('Função excluída com sucesso.', 'success')
    except Exception as e:
        # O banco pode bloquear a exclusão se houver usuários vinculados (FOREIGN KEY).
        flash(f'Erro ao excluir função: {e}', 'danger')

    return redirect(url_for('funcoes_listar'))


# ─────────────────────────────────────────────────────────────────────────────
# Usuários — CRUD completo
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/usuarios/listar')
def usuarios_listar():
    """
    Lista todos os usuários cadastrados.
    Uso JOIN para trazer o nome da função junto com os dados do usuário.
    """
    sql = '''
        SELECT
            u.id_usuario,
            u.nome,
            u.email,
            u.celular,
            u.status,
            f.nome AS funcao
        FROM usuarios AS u
        INNER JOIN funcoes AS f ON u.funcao_id = f.id_funcao
        ORDER BY u.id_usuario DESC
    '''
    lista_dados = execute_query(sql, fetch=True)
    return render_template('dashboard/usuarios/listar.html', dados=lista_dados)


@app.route('/usuarios/cadastrar', methods=['GET', 'POST'])
def usuarios_cadastrar():
    """
    Cadastro de novo usuário com validações e hash de senha.
    GET: exibe o formulário com a lista de funções disponíveis.
    POST: valida, gera o hash da senha e insere no banco.
    """
    if request.method == 'POST':

        # Leio todos os campos do formulário.
        nome            = request.form.get('nome', '').strip()
        cpf             = request.form.get('cpf', '').strip()
        # or None converte string vazia em NULL para campos opcionais no banco.
        data_nascimento = request.form.get('data_nascimento', '').strip() or None
        email           = request.form.get('email', '').strip()
        celular         = request.form.get('celular', '').strip()
        cep             = request.form.get('cep', '').strip()
        logradouro      = request.form.get('logradouro', '').strip()
        numero          = request.form.get('numero', '').strip()
        complemento     = request.form.get('complemento', '').strip()
        bairro          = request.form.get('bairro', '').strip()
        cidade          = request.form.get('cidade', '').strip()
        estado          = request.form.get('estado', '').strip()
        senha           = request.form.get('senha', '').strip()
        confirmar_senha = request.form.get('confirmar_senha', '').strip()
        funcao_id       = request.form.get('funcao_id', '').strip()
        status          = request.form.get('status', 'Ativo')

        # Validação 1: campos obrigatórios não podem estar vazios.
        if not all([nome, cpf, email, celular, estado, senha, funcao_id]):
            flash('Preencha todos os campos obrigatórios.', 'danger')
            return redirect(url_for('usuarios_cadastrar'))

        # Validação 2: as duas senhas precisam ser idênticas.
        if senha != confirmar_senha:
            flash('As senhas não conferem.', 'danger')
            return redirect(url_for('usuarios_cadastrar'))

        # Validação 3: a senha deve ter pelo menos 8 caracteres.
        if len(senha) < 8:
            flash('A senha deve ter pelo menos 8 caracteres.', 'danger')
            return redirect(url_for('usuarios_cadastrar'))

        # Validação 4: verifica duplicidade de e-mail ou CPF no banco.
        existente = execute_one(
            'SELECT nome FROM usuarios WHERE email = %s OR cpf = %s',
            (email, cpf)
        )
        if existente:
            flash('E-mail ou CPF já cadastrados.', 'danger')
            return redirect(url_for('usuarios_cadastrar'))

        # Gero o hash da senha antes de salvar. Nunca salvo senha em texto puro!
        senha_hash = generate_password_hash(senha)

        try:
            sql = '''
                INSERT INTO usuarios
                    (nome, cpf, data_nascimento, email, celular,
                     cep, logradouro, numero, complemento, bairro,
                     cidade, estado, senha, status, funcao_id)
                VALUES
                    (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            '''
            dados = (
                nome, cpf, data_nascimento, email, celular,
                cep, logradouro, numero, complemento, bairro,
                cidade, estado, senha_hash, status, funcao_id
            )
            execute_query(sql, dados)
            flash(f'Usuário <b>{nome}</b> cadastrado com sucesso!', 'success')
            return redirect(url_for('usuarios_listar'))

        except Exception as e:
            flash(f'Erro ao cadastrar usuário: {e}', 'danger')
            return redirect(url_for('usuarios_cadastrar'))

    # Se for GET, busco as funções disponíveis para popular o <select> do formulário.
    lista_funcoes = execute_query(
        "SELECT id_funcao, nome FROM funcoes WHERE status = 'Ativo'",
        fetch=True
    )
    return render_template('dashboard/usuarios/form.html',
                           titulo='Cadastrar Usuário',
                           modo='cadastrar',
                           item=None,
                           lista_funcoes=lista_funcoes)


@app.route('/usuarios/visualizar/<int:id>')
def usuarios_visualizar(id):
    """Busca um usuário pelo id e exibe os detalhes completos."""
    sql = '''
        SELECT u.*, f.nome AS funcao_nome
        FROM usuarios u
        INNER JOIN funcoes f ON u.funcao_id = f.id_funcao
        WHERE u.id_usuario = %s
    '''
    item = execute_one(sql, (id,))

    if not item:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('usuarios_listar'))

    return render_template('dashboard/usuarios/visualizar.html', item=item)


@app.route('/usuarios/alterar/<int:id>', methods=['GET', 'POST'])
def usuarios_alterar(id):
    """
    Alteração dos dados de um usuário existente.
    A senha só é alterada se o campo for preenchido.
    """
    if request.method == 'POST':
        nome      = request.form.get('nome', '').strip()
        cpf       = request.form.get('cpf', '').strip()
        email     = request.form.get('email', '').strip()
        celular   = request.form.get('celular', '').strip()
        estado    = request.form.get('estado', '').strip()
        funcao_id = request.form.get('funcao_id', '').strip()
        status    = request.form.get('status', 'Ativo')
        nova_senha = request.form.get('nova_senha', '').strip()

        if not all([nome, cpf, email, celular, estado, funcao_id]):
            flash('Preencha todos os campos obrigatórios.', 'danger')
            return redirect(url_for('usuarios_alterar', id=id))

        try:
            if nova_senha:
                # Se uma nova senha foi digitada, gero o hash e atualizo.
                if len(nova_senha) < 8:
                    flash('A nova senha deve ter pelo menos 8 caracteres.', 'danger')
                    return redirect(url_for('usuarios_alterar', id=id))
                senha_hash = generate_password_hash(nova_senha)
                sql = '''
                    UPDATE usuarios SET
                        nome = %s, cpf = %s, email = %s, celular = %s,
                        estado = %s, funcao_id = %s, status = %s, senha = %s
                    WHERE id_usuario = %s
                '''
                dados = (nome, cpf, email, celular, estado, funcao_id, status, senha_hash, id)
            else:
                # Se a senha ficou em branco, mantenho a senha atual sem alterar.
                sql = '''
                    UPDATE usuarios SET
                        nome = %s, cpf = %s, email = %s, celular = %s,
                        estado = %s, funcao_id = %s, status = %s
                    WHERE id_usuario = %s
                '''
                dados = (nome, cpf, email, celular, estado, funcao_id, status, id)

            execute_query(sql, dados)
            flash(f'Usuário <b>{nome}</b> alterado com sucesso!', 'success')
            return redirect(url_for('usuarios_listar'))

        except Exception as e:
            flash(f'Erro ao alterar usuário: {e}', 'danger')
            return redirect(url_for('usuarios_alterar', id=id))

    # Se for GET, busco os dados atuais para preencher o formulário.
    item = execute_one('SELECT * FROM usuarios WHERE id_usuario = %s', (id,))
    if not item:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('usuarios_listar'))

    lista_funcoes = execute_query("SELECT id_funcao, nome FROM funcoes WHERE status = 'Ativo'", fetch=True)
    return render_template('dashboard/usuarios/form.html',
                           titulo='Alterar Usuário',
                           modo='alterar',
                           item=item,
                           lista_funcoes=lista_funcoes)


@app.route('/usuarios/excluir/<int:id>', methods=['POST'])
def usuarios_excluir(id):
    """Exclui um usuário. Só aceita POST para evitar exclusão acidental."""
    try:
        execute_query('DELETE FROM usuarios WHERE id_usuario = %s', (id,))
        flash('Usuário excluído com sucesso.', 'success')
    except Exception as e:
        flash(f'Erro ao excluir usuário: {e}', 'danger')

    return redirect(url_for('usuarios_listar'))


# ─────────────────────────────────────────────────────────────────────────────
# Cardápio — CRUD completo
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/cardapio/listar')
def cardapio_listar():
    """Lista todos os itens do cardápio ordenados do mais recente para o mais antigo."""
    sql = '''
        SELECT id_cardapio, nome, descricao, preco, categoria, disponivel, status
        FROM cardapio
        ORDER BY id_cardapio DESC
    '''
    lista_dados = execute_query(sql, fetch=True)
    return render_template('dashboard/cardapio/listar.html', dados=lista_dados)


@app.route('/cardapio/cadastrar', methods=['GET', 'POST'])
def cardapio_cadastrar():
    """
    Cadastro de novo item no cardápio.
    GET: exibe o formulário.
    POST: valida os dados e insere no banco.
    """
    if request.method == 'POST':
        nome       = request.form.get('nome', '').strip()
        descricao  = request.form.get('descricao', '').strip()
        preco      = request.form.get('preco', '').strip()
        categoria  = request.form.get('categoria', '').strip()
        disponivel = 1 if request.form.get('disponivel') else 0
        status     = request.form.get('status', 'Ativo')

        # Valido os campos obrigatórios.
        if not all([nome, preco, categoria]):
            flash('Preencha todos os campos obrigatórios.', 'danger')
            return redirect(url_for('cardapio_cadastrar'))

        try:
            sql = '''
                INSERT INTO cardapio (nome, descricao, preco, categoria, disponivel, status)
                VALUES (%s, %s, %s, %s, %s, %s)
            '''
            execute_query(sql, (nome, descricao, preco, categoria, disponivel, status))
            flash(f'Item <b>{nome}</b> adicionado ao cardápio!', 'success')
            return redirect(url_for('cardapio_listar'))

        except Exception as e:
            flash(f'Erro ao cadastrar item: {e}', 'danger')
            return redirect(url_for('cardapio_cadastrar'))

    return render_template('dashboard/cardapio/form.html',
                           titulo='Cadastrar Item', modo='cadastrar', item=None)


@app.route('/cardapio/visualizar/<int:id>')
def cardapio_visualizar(id):
    """Exibe os detalhes de um item do cardápio."""
    item = execute_one('SELECT * FROM cardapio WHERE id_cardapio = %s', (id,))

    if not item:
        flash('Item não encontrado no cardápio.', 'danger')
        return redirect(url_for('cardapio_listar'))

    return render_template('dashboard/cardapio/visualizar.html', item=item)


@app.route('/cardapio/alterar/<int:id>', methods=['GET', 'POST'])
def cardapio_alterar(id):
    """Alteração de um item do cardápio existente."""
    if request.method == 'POST':
        nome       = request.form.get('nome', '').strip()
        descricao  = request.form.get('descricao', '').strip()
        preco      = request.form.get('preco', '').strip()
        categoria  = request.form.get('categoria', '').strip()
        disponivel = 1 if request.form.get('disponivel') else 0
        status     = request.form.get('status', 'Ativo')

        if not all([nome, preco, categoria]):
            flash('Preencha todos os campos obrigatórios.', 'danger')
            return redirect(url_for('cardapio_alterar', id=id))

        try:
            sql = '''
                UPDATE cardapio SET
                    nome = %s, descricao = %s, preco = %s,
                    categoria = %s, disponivel = %s, status = %s
                WHERE id_cardapio = %s
            '''
            execute_query(sql, (nome, descricao, preco, categoria, disponivel, status, id))
            flash(f'Item <b>{nome}</b> atualizado com sucesso!', 'success')
            return redirect(url_for('cardapio_listar'))

        except Exception as e:
            flash(f'Erro ao atualizar item: {e}', 'danger')
            return redirect(url_for('cardapio_alterar', id=id))

    item = execute_one('SELECT * FROM cardapio WHERE id_cardapio = %s', (id,))
    if not item:
        flash('Item não encontrado.', 'danger')
        return redirect(url_for('cardapio_listar'))

    return render_template('dashboard/cardapio/form.html',
                           titulo='Alterar Item', modo='alterar', item=item)


@app.route('/cardapio/excluir/<int:id>', methods=['POST'])
def cardapio_excluir(id):
    """Exclui um item do cardápio."""
    try:
        execute_query('DELETE FROM cardapio WHERE id_cardapio = %s', (id,))
        flash('Item removido do cardápio.', 'success')
    except Exception as e:
        flash(f'Erro ao remover item: {e}', 'danger')

    return redirect(url_for('cardapio_listar'))


# ─────────────────────────────────────────────────────────────────────────────
# Pedidos — CRUD completo
# ─────────────────────────────────────────────────────────────────────────────

@app.route('/pedidos/listar')
def pedidos_listar():
    """
    Lista todos os pedidos com o nome do funcionário que abriu cada um.
    Uso LEFT JOIN para exibir o pedido mesmo se o usuário tiver sido excluído.
    """
    sql = '''
        SELECT
            p.id_pedido,
            p.mesa,
            p.cliente,
            p.total,
            p.status,
            p.criado_em,
            u.nome AS atendente
        FROM pedidos AS p
        LEFT JOIN usuarios AS u ON p.usuario_id = u.id_usuario
        ORDER BY p.id_pedido DESC
    '''
    lista_dados = execute_query(sql, fetch=True)
    return render_template('dashboard/pedidos/listar.html', dados=lista_dados)


@app.route('/pedidos/cadastrar', methods=['GET', 'POST'])
def pedidos_cadastrar():
    """
    Abre um novo pedido para uma mesa.
    GET: exibe o formulário.
    POST: insere o pedido no banco.
    """
    if request.method == 'POST':
        mesa        = request.form.get('mesa', '').strip()
        cliente     = request.form.get('cliente', '').strip()
        total       = request.form.get('total', '0').strip()
        observacoes = request.form.get('observacoes', '').strip()
        status      = request.form.get('status', 'Aberto')
        # Pego o id do usuário logado na sessão para registrar quem abriu o pedido.
        usuario_id  = session.get('usuario_id')

        if not mesa:
            flash('O número da <b>mesa</b> é obrigatório.', 'danger')
            return redirect(url_for('pedidos_cadastrar'))

        try:
            sql = '''
                INSERT INTO pedidos (mesa, cliente, total, observacoes, status, usuario_id)
                VALUES (%s, %s, %s, %s, %s, %s)
            '''
            execute_query(sql, (mesa, cliente, total, observacoes, status, usuario_id))
            flash(f'Pedido da mesa <b>{mesa}</b> aberto com sucesso!', 'success')
            return redirect(url_for('pedidos_listar'))

        except Exception as e:
            flash(f'Erro ao abrir pedido: {e}', 'danger')
            return redirect(url_for('pedidos_cadastrar'))

    return render_template('dashboard/pedidos/form.html',
                           titulo='Novo Pedido', modo='cadastrar', item=None)


@app.route('/pedidos/visualizar/<int:id>')
def pedidos_visualizar(id):
    """Exibe os detalhes de um pedido específico."""
    sql = '''
        SELECT p.*, u.nome AS atendente
        FROM pedidos p
        LEFT JOIN usuarios u ON p.usuario_id = u.id_usuario
        WHERE p.id_pedido = %s
    '''
    item = execute_one(sql, (id,))

    if not item:
        flash('Pedido não encontrado.', 'danger')
        return redirect(url_for('pedidos_listar'))

    return render_template('dashboard/pedidos/visualizar.html', item=item)


@app.route('/pedidos/alterar/<int:id>', methods=['GET', 'POST'])
def pedidos_alterar(id):
    """Alteração dos dados de um pedido existente (ex: atualizar status ou total)."""
    if request.method == 'POST':
        mesa        = request.form.get('mesa', '').strip()
        cliente     = request.form.get('cliente', '').strip()
        total       = request.form.get('total', '0').strip()
        observacoes = request.form.get('observacoes', '').strip()
        status      = request.form.get('status', 'Aberto')

        if not mesa:
            flash('O número da <b>mesa</b> é obrigatório.', 'danger')
            return redirect(url_for('pedidos_alterar', id=id))

        try:
            sql = '''
                UPDATE pedidos SET
                    mesa = %s, cliente = %s, total = %s,
                    observacoes = %s, status = %s
                WHERE id_pedido = %s
            '''
            execute_query(sql, (mesa, cliente, total, observacoes, status, id))
            flash(f'Pedido da mesa <b>{mesa}</b> atualizado!', 'success')
            return redirect(url_for('pedidos_listar'))

        except Exception as e:
            flash(f'Erro ao atualizar pedido: {e}', 'danger')
            return redirect(url_for('pedidos_alterar', id=id))

    item = execute_one('SELECT * FROM pedidos WHERE id_pedido = %s', (id,))
    if not item:
        flash('Pedido não encontrado.', 'danger')
        return redirect(url_for('pedidos_listar'))

    return render_template('dashboard/pedidos/form.html',
                           titulo='Alterar Pedido', modo='alterar', item=item)


@app.route('/pedidos/excluir/<int:id>', methods=['POST'])
def pedidos_excluir(id):
    """Cancela/exclui um pedido do banco."""
    try:
        execute_query('DELETE FROM pedidos WHERE id_pedido = %s', (id,))
        flash('Pedido excluído com sucesso.', 'success')
    except Exception as e:
        flash(f'Erro ao excluir pedido: {e}', 'danger')

    return redirect(url_for('pedidos_listar'))


# ─────────────────────────────────────────────────────────────────────────────
# Inicialização do servidor
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    # debug=True ativa o recarregamento automático e as mensagens de erro detalhadas.
    # Em produção, isso deve ser False.
    app.run(debug=True)
