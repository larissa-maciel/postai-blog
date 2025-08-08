import pytest
import sqlite3
import io
import sys
import os
from unittest.mock import MagicMock


# Adiciona a pasta src ao caminho de importação
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

# Importa as funções que serão testadas
from blog import (
    cadastrar_usuario,
    login,
    publicar,
    criar_grupo,
    entrar_grupo
)

# FIXTURES DO PYTEST 

@pytest.fixture
def db_connection(monkeypatch):
    """Cria e limpa um banco de dados em memória para cada teste."""
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, senha TEXT NOT NULL, banido INTEGER DEFAULT 0)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS postagens (id INTEGER PRIMARY KEY AUTOINCREMENT, autor_id INTEGER, assunto TEXT, conteudo TEXT NOT NULL, timestamp TEXT NOT NULL, FOREIGN KEY (autor_id) REFERENCES usuarios(id))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS grupos (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, criador_id INTEGER, FOREIGN KEY (criador_id) REFERENCES usuarios(id))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS membros_grupo (usuario_id INTEGER, grupo_id INTEGER, is_admin INTEGER DEFAULT 0, PRIMARY KEY (usuario_id, grupo_id), FOREIGN KEY (usuario_id) REFERENCES usuarios(id), FOREIGN KEY (grupo_id) REFERENCES grupos(id))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS mensagens_grupo (id INTEGER PRIMARY KEY AUTOINCREMENT, grupo_id INTEGER, autor_id INTEGER, conteudo TEXT NOT NULL, timestamp TEXT NOT NULL, FOREIGN KEY (grupo_id) REFERENCES grupos(id), FOREIGN KEY (autor_id) REFERENCES usuarios(id))''')
    conn.commit()
    monkeypatch.setattr('blog.conn', conn)
    monkeypatch.setattr('blog.cursor', cursor)
    yield conn, cursor
    conn.close()

@pytest.fixture
def mock_clean_input(monkeypatch):
    """Fixture que cria mocks para input e getpass com saída de terminal limpa."""
    def mock_input_com_newline(prompt):
        print(prompt)
        return sys.stdin.readline().strip()

    def mock_getpass_com_newline(prompt):
        print(prompt)
        return sys.stdin.readline().strip()

    monkeypatch.setattr('builtins.input', mock_input_com_newline)
    monkeypatch.setattr('getpass.getpass', mock_getpass_com_newline)

    class InputManager:
        def set_responses(self, responses):
            input_string = '\n'.join(map(str, responses))
            monkeypatch.setattr('sys.stdin', io.StringIO(input_string))

    yield InputManager()




def test_cadastrar_usuario_sucesso(db_connection, mock_clean_input, capsys):
    """Teste de caminho feliz: cadastro bem-sucedido."""
    mock_clean_input.set_responses(['novo_user', 'senha_segura_123'])
    cadastrar_usuario()
    captured = capsys.readouterr()
    assert "Usuário 'novo_user' cadastrado com sucesso!" in captured.out

def test_cadastrar_usuario_ja_existente(db_connection, mock_clean_input, capsys):
    """Teste de falha: usuário já existe."""
    conn, cursor = db_connection
    cursor.execute("INSERT INTO usuarios (username, senha) VALUES (?, ?)", ('user_existente', 'senha123'))
    conn.commit()
    mock_clean_input.set_responses(['user_existente'])
    cadastrar_usuario()
    captured = capsys.readouterr()
    assert "Usuário já existe!" in captured.out

@pytest.mark.parametrize(
    "username, password, description",
    [
        ('user_curto', '123', 'senha muito curta'),
        ('user_letras', 'senhasemnumeros', 'senha longa só com letras'),
        ('user_numeros', '12345678', 'senha longa só com números')
    ]
)
def test_cadastrar_usuario_com_senhas_invalidas(db_connection, mock_clean_input, capsys, username, password, description):
    """Teste parametrizado que verifica vários cenários de senha inválida."""
    mock_clean_input.set_responses([username, password])
    cadastrar_usuario()
    captured = capsys.readouterr()
    assert "Senha deve ter pelo menos 8 caracteres e conter números e letras." in captured.out



def test_login_sucesso(db_connection, mock_clean_input):
    """Teste de caminho feliz: login bem-sucedido."""
    conn, cursor = db_connection
    cursor.execute("INSERT INTO usuarios (username, senha) VALUES (?, ?)", ('user_login', 'senha_correta'))
    conn.commit()
    mock_clean_input.set_responses(['user_login', 'senha_correta'])
    resultado = login()
    assert resultado is not None
    assert resultado['username'] == 'user_login'

@pytest.mark.parametrize(
    "setup_user, login_attempt, expected_message, description",
    [
        (
            {'username': 'user_login', 'senha': 'senha_correta', 'banido': 0},
            {'username': 'user_login', 'senha': 'senha_errada'},
            "Usuário ou senha incorretos!",
            "senha incorreta"
        ),
        (
            {'username': 'user_banido', 'senha': 'senha123', 'banido': 1},
            {'username': 'user_banido', 'senha': 'senha123'},
            "Usuário banido. Acesso negado.",
            "usuário banido"
        )
    ]
)
def test_login_com_falha(db_connection, mock_clean_input, capsys, setup_user, login_attempt, expected_message, description):
    """Teste parametrizado que verifica cenários de falha de login."""
    
    conn, cursor = db_connection
    cursor.execute("INSERT INTO usuarios (username, senha, banido) VALUES (?, ?, ?)",
    (setup_user['username'], setup_user['senha'], setup_user['banido']))
    conn.commit()
    
    mock_clean_input.set_responses([login_attempt['username'], login_attempt['senha']])
    
    
    resultado = login()

    
    assert resultado is None
    captured = capsys.readouterr()
    assert expected_message in captured.out



def test_publicar_postagem_sucesso(db_connection, mock_clean_input, capsys):
    conn, cursor = db_connection
    cursor.execute("INSERT INTO usuarios (id, username, senha) VALUES (?, ?, ?)", (1, 'autor_teste', 'senha123'))
    conn.commit()
    usuario_logado = {'id': 1, 'username': 'autor_teste'}
    mock_clean_input.set_responses(['Assunto do Teste', 'Conteúdo do post de teste.'])
    publicar(usuario_logado)
    captured = capsys.readouterr()
    assert "Postagem publicada com sucesso!" in captured.out

def test_criar_grupo_sucesso(db_connection, mock_clean_input, capsys):
    conn, cursor = db_connection
    cursor.execute("INSERT INTO usuarios (id, username, senha) VALUES (?, ?, ?)", (10, 'criador_de_grupos', 'senhaforte'))
    conn.commit()
    usuario_logado = {'id': 10, 'username': 'criador_de_grupos'}
    mock_clean_input.set_responses(['Grupo dos Vencedores'])
    criar_grupo(usuario_logado)
    captured = capsys.readouterr()
    assert "Grupo 'Grupo dos Vencedores' criado com sucesso!" in captured.out

def test_entrar_em_grupo_sucesso(db_connection, mock_clean_input, capsys):
    conn, cursor = db_connection
    cursor.execute("INSERT INTO usuarios (id, username, senha) VALUES (?, ?, ?)", (1, 'dono_do_grupo', 'senha1'))
    cursor.execute("INSERT INTO usuarios (id, username, senha) VALUES (?, ?, ?)", (2, 'novo_membro', 'senha2'))
    cursor.execute("INSERT INTO grupos (id, nome, criador_id) VALUES (?, ?, ?)", (99, 'Grupo de Boas-Vindas', 1))
    conn.commit()
    usuario_que_vai_entrar = {'id': 2, 'username': 'novo_membro'}
    mock_clean_input.set_responses([99])
    entrar_grupo(usuario_que_vai_entrar)
    captured = capsys.readouterr()
    assert "Entrou no grupo com sucesso!" in captured.out

def test_tentar_entrar_em_grupo_que_ja_e_membro(db_connection, mock_clean_input, capsys):
    conn, cursor = db_connection
    cursor.execute("INSERT INTO usuarios (id, username, senha) VALUES (?, ?, ?)", (1, 'membro_antigo', 'senha1'))
    cursor.execute("INSERT INTO grupos (id, nome, criador_id) VALUES (?, ?, ?)", (101, 'Clube dos Veteranos', 1))
    cursor.execute("INSERT INTO membros_grupo (usuario_id, grupo_id) VALUES (?, ?)", (1, 101))
    conn.commit()
    usuario_membro = {'id': 1, 'username': 'membro_antigo'}
    mock_clean_input.set_responses([101])
    entrar_grupo(usuario_membro)
    captured = capsys.readouterr()
    assert "Você já é membro deste grupo." in captured.out