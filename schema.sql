-- As linhas que começam com "--" são comentários no SQL e não são executadas.

-- Caso precise apagar e recriar o banco do zero durante o desenvolvimento,
-- descomente a linha abaixo removendo os dois traços.
-- DROP DATABASE IF EXISTS restaurante_gestor;

-- Cria o banco de dados principal do projeto.
-- IF NOT EXISTS garante que não vai dar erro se o banco já existir.
-- utf8mb4 suporta acentos e emojis (caracteres especiais do português).
CREATE DATABASE IF NOT EXISTS restaurante_gestor
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Diz ao MySQL para usar este banco nas próximas instruções.
USE restaurante_gestor;

-- ─────────────────────────────────────────────────────────────────────────────
-- Tabela: funcoes
-- Armazena os tipos de perfil de acesso dos usuários do sistema.
-- Exemplos: Administrador, Garçom, Cozinheiro, Caixa.
-- ─────────────────────────────────────────────────────────────────────────────

-- DROP TABLE IF EXISTS funcoes;

CREATE TABLE IF NOT EXISTS funcoes (

    -- Chave primária: número único gerado automaticamente para cada registro.
    id_funcao BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    -- Nome da função. UNIQUE impede cadastros duplicados.
    nome VARCHAR(50) NOT NULL UNIQUE,

    -- Status define se a função ainda está em uso ou foi desativada.
    status ENUM('Ativo', 'Inativo') DEFAULT 'Ativo',

    -- Descrição opcional explicando o que esta função pode fazer no sistema.
    descricao VARCHAR(255),

    -- Permissões da função: 0 = sem acesso, 1 = com acesso.
    gerenciar_funcoes  BOOLEAN DEFAULT 0,
    gerenciar_usuarios BOOLEAN DEFAULT 0,
    gerenciar_cardapio BOOLEAN DEFAULT 0,
    gerenciar_pedidos  BOOLEAN DEFAULT 0,

    -- Campos de log: registram quando o registro foi criado e modificado.
    criado_em   DATETIME DEFAULT CURRENT_TIMESTAMP,
    alterado_em DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Tabela: usuarios
-- Armazena os dados dos funcionários e administradores do restaurante.
-- ─────────────────────────────────────────────────────────────────────────────

-- DROP TABLE IF EXISTS usuarios;

CREATE TABLE IF NOT EXISTS usuarios (

    id_usuario BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    -- Dados pessoais do funcionário.
    nome            VARCHAR(255) NOT NULL,

    -- CPF único para cada usuário. NOT NULL = obrigatório.
    cpf             VARCHAR(14)  NOT NULL UNIQUE,

    -- Data de nascimento é opcional (NULL permite campo vazio).
    data_nascimento DATE NULL,

    -- Email único, serve também como login no sistema.
    email    VARCHAR(255) NOT NULL UNIQUE,
    celular  VARCHAR(20)  NOT NULL,

    -- Endereço completo do funcionário (todos opcionais).
    cep         VARCHAR(9),
    logradouro  VARCHAR(255),
    numero      VARCHAR(20),
    complemento VARCHAR(100),
    bairro      VARCHAR(100),
    cidade      VARCHAR(100),

    -- Estado é obrigatório (abreviação de 2 letras, ex: SP, MG).
    estado CHAR(2)     NOT NULL,
    pais   VARCHAR(50) DEFAULT 'Brasil',

    -- Senha armazenada como hash: nunca guardamos a senha em texto puro.
    senha  VARCHAR(255) NOT NULL,

    status ENUM('Ativo', 'Inativo') DEFAULT 'Ativo',

    -- Vincula o usuário a uma função existente na tabela funcoes.
    funcao_id BIGINT UNSIGNED NOT NULL,

    criado_em   DATETIME DEFAULT CURRENT_TIMESTAMP,
    alterado_em DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    -- FOREIGN KEY garante que funcao_id sempre aponta para uma função real.
    CONSTRAINT fk_usuario_funcao
    FOREIGN KEY (funcao_id) REFERENCES funcoes (id_funcao)
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Tabela: cardapio
-- Armazena todos os itens do cardápio do restaurante.
-- ─────────────────────────────────────────────────────────────────────────────

-- DROP TABLE IF EXISTS cardapio;

CREATE TABLE IF NOT EXISTS cardapio (

    id_cardapio BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    -- Nome do prato ou bebida.
    nome        VARCHAR(150) NOT NULL,

    -- Descrição dos ingredientes ou informações adicionais.
    descricao   VARCHAR(500),

    -- Preço com até 8 dígitos antes da vírgula e 2 casas decimais.
    preco       DECIMAL(10, 2) NOT NULL,

    -- Categoria do item (Entrada, Prato Principal, Sobremesa, Bebida...).
    categoria   VARCHAR(50) NOT NULL,

    -- Disponivel indica se o item pode ser pedido no momento.
    disponivel  BOOLEAN DEFAULT 1,

    status ENUM('Ativo', 'Inativo') DEFAULT 'Ativo',

    criado_em   DATETIME DEFAULT CURRENT_TIMESTAMP,
    alterado_em DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Tabela: pedidos
-- Registra os pedidos feitos pelos clientes nas mesas.
-- ─────────────────────────────────────────────────────────────────────────────

-- DROP TABLE IF EXISTS pedidos;

CREATE TABLE IF NOT EXISTS pedidos (

    id_pedido BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    -- Número da mesa onde foi feito o pedido.
    mesa        INT UNSIGNED NOT NULL,

    -- Nome do cliente (opcional, para identificação).
    cliente     VARCHAR(150),

    -- Valor total do pedido calculado.
    total       DECIMAL(10, 2) DEFAULT 0.00,

    -- Status do pedido: do momento em que é aberto até o pagamento.
    status ENUM('Aberto', 'Em Preparo', 'Pronto', 'Entregue', 'Cancelado') DEFAULT 'Aberto',

    -- Observações adicionais (sem glúten, sem cebola, etc.).
    observacoes TEXT,

    -- Quem abriu o pedido (o garçom ou atendente logado).
    usuario_id BIGINT UNSIGNED,

    criado_em   DATETIME DEFAULT CURRENT_TIMESTAMP,
    alterado_em DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    -- Chave estrangeira com o funcionário que registrou o pedido.
    CONSTRAINT fk_pedido_usuario
    FOREIGN KEY (usuario_id) REFERENCES usuarios (id_usuario)
        ON DELETE SET NULL
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Dados iniciais (seed)
-- Inserimos uma função de administrador para o sistema poder ser usado.
-- ─────────────────────────────────────────────────────────────────────────────
INSERT IGNORE INTO funcoes (nome, status, descricao, gerenciar_funcoes, gerenciar_usuarios, gerenciar_cardapio, gerenciar_pedidos)
VALUES ('Administrador', 'Ativo', 'Acesso total ao sistema', 1, 1, 1, 1);

INSERT IGNORE INTO funcoes (nome, status, descricao, gerenciar_pedidos)
VALUES ('Garçom', 'Ativo', 'Responsável por registrar e acompanhar os pedidos', 1);

INSERT IGNORE INTO funcoes (nome, status, descricao)
VALUES ('Cozinheiro', 'Ativo', 'Visualiza os pedidos para preparo');
