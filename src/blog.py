import sqlite3
import getpass
import datetime

conn = sqlite3.connect('blog.db')
cursor = conn.cursor()

cursor.execute('''
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        senha TEXT NOT NULL,
        banido INTEGER DEFAULT 0
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS postagens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        autor_id INTEGER,
        assunto TEXT,
        conteudo TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (autor_id) REFERENCES usuarios(id)
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS grupos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        criador_id INTEGER,
        FOREIGN KEY (criador_id) REFERENCES usuarios(id)
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS membros_grupo (
        usuario_id INTEGER,
        grupo_id INTEGER,
        is_admin INTEGER DEFAULT 0,
        PRIMARY KEY (usuario_id, grupo_id),
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
        FOREIGN KEY (grupo_id) REFERENCES grupos(id)
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS mensagens_grupo (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        grupo_id INTEGER,
        autor_id INTEGER,
        conteudo TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (grupo_id) REFERENCES grupos(id),
        FOREIGN KEY (autor_id) REFERENCES usuarios(id)
    )
''')

conn.commit()

def cadastrar_usuario():
    username = input("Digite um nome de usuário: ").strip()
    cursor.execute("SELECT * FROM usuarios WHERE username = ?", (username,))
    if cursor.fetchone():
        print("Usuário já existe!")
        return
    senha = getpass.getpass("Digite uma senha: ")
    if len(senha) < 8 or senha.isalpha():
        print("Senha deve ter pelo menos 8 caracteres e conter números e letras.")
        return
    cursor.execute("INSERT INTO usuarios (username, senha) VALUES (?, ?)", (username, senha))
    conn.commit()
    print(f"Usuário '{username}' cadastrado com sucesso!")

def login():
    username = input("Digite seu nome de usuário: ").strip()
    senha = getpass.getpass("Digite sua senha: ")
    cursor.execute("SELECT id, banido FROM usuarios WHERE username = ? AND senha = ?", (username, senha))
    resultado = cursor.fetchone()
    if resultado:
        if resultado[1]:
            print("Usuário banido. Acesso negado.")
            return None
        print(f"Login realizado como '{username}'!")
        return {'id': resultado[0], 'username': username}
    print("Usuário ou senha incorretos!")
    return None

def publicar(usuario):
    assunto = input("Assunto: ").strip()
    conteudo = input("Escreva sua postagem: ").strip()
    if conteudo:
        timestamp = datetime.datetime.now().isoformat()
        cursor.execute("INSERT INTO postagens (autor_id, assunto, conteudo, timestamp) VALUES (?, ?, ?, ?)",
        (usuario['id'], assunto, conteudo, timestamp))
        conn.commit()
        print("Postagem publicada com sucesso!")
    else:
        print("Postagem vazia!")

def listar_postagens():
    cursor.execute('''
        SELECT u.username, p.assunto, p.conteudo, p.timestamp FROM postagens p
        JOIN usuarios u ON u.id = p.autor_id
        ORDER BY p.id
    ''')
    resultados = cursor.fetchall()
    if not resultados:
        print("Nenhuma postagem ainda.")
    else:
        print("\n=== Postagens ===")
        for autor, assunto, conteudo, timestamp in resultados:
            print(f"[{timestamp}] {autor} - {assunto}: {conteudo}")
        print("=================\n")

def criar_grupo(usuario):
    nome = input("Nome do grupo: ").strip()
    cursor.execute("INSERT INTO grupos (nome, criador_id) VALUES (?, ?)", (nome, usuario['id']))
    grupo_id = cursor.lastrowid
    cursor.execute("INSERT INTO membros_grupo (usuario_id, grupo_id, is_admin) VALUES (?, ?, 1)", (usuario['id'], grupo_id))
    conn.commit()
    print(f"Grupo '{nome}' criado com sucesso!")

def entrar_grupo(usuario):
    listar_grupos()
    grupo_id = input("ID do grupo que deseja entrar: ").strip()
    cursor.execute("SELECT * FROM membros_grupo WHERE usuario_id = ? AND grupo_id = ?", (usuario['id'], grupo_id))
    if cursor.fetchone():
        print("Você já é membro deste grupo.")
    else:
        cursor.execute("INSERT INTO membros_grupo (usuario_id, grupo_id) VALUES (?, ?)", (usuario['id'], grupo_id))
        conn.commit()
        print("Entrou no grupo com sucesso!")

def listar_grupos():
    cursor.execute("SELECT g.id, g.nome, u.username FROM grupos g JOIN usuarios u ON u.id = g.criador_id")
    grupos = cursor.fetchall()
    print("\n=== Grupos Disponíveis ===")
    for gid, nome, criador in grupos:
        print(f"ID: {gid} | Nome: {nome} | Criador: {criador}")
    print("===========================\n")

def mensagens_grupo(usuario):
    listar_grupos()
    grupo_id = input("ID do grupo: ").strip()
    cursor.execute("SELECT * FROM membros_grupo WHERE usuario_id = ? AND grupo_id = ?", (usuario['id'], grupo_id))
    if not cursor.fetchone():
        print("Você não é membro deste grupo.")
        return
    while True:
        print("1 - Ver mensagens")
        print("2 - Enviar mensagem")
        print("3 - Remover membro (admin)")
        print("4 - Sair")
        opcao = input("Escolha: ")
        if opcao == '1':
            cursor.execute('''
                SELECT u.username, m.conteudo, m.timestamp FROM mensagens_grupo m
                JOIN usuarios u ON u.id = m.autor_id
                WHERE m.grupo_id = ? ORDER BY m.id
            ''', (grupo_id,))
            for autor, conteudo, timestamp in cursor.fetchall():
                print(f"[{timestamp}] {autor}: {conteudo}")
        elif opcao == '2':
            conteudo = input("Mensagem: ").strip()
            timestamp = datetime.datetime.now().isoformat()
            cursor.execute("INSERT INTO mensagens_grupo (grupo_id, autor_id, conteudo, timestamp) VALUES (?, ?, ?, ?)",
            (grupo_id, usuario['id'], conteudo, timestamp))
            conn.commit()
        elif opcao == '3':
            cursor.execute("SELECT is_admin FROM membros_grupo WHERE usuario_id = ? AND grupo_id = ?", (usuario['id'], grupo_id))
            if cursor.fetchone()[0] != 1:
                print("Apenas administradores podem remover membros.")
                continue
            user_remover = input("ID do usuário a remover: ").strip()
            if str(usuario['id']) == user_remover:
                print("Você não pode se remover!")
                continue
            cursor.execute("DELETE FROM membros_grupo WHERE usuario_id = ? AND grupo_id = ?", (user_remover, grupo_id))
            conn.commit()
            print("Membro removido.")
        elif opcao == '4':
            break
        else:
            print("Opção inválida!")

def menu():
    while True:
        print("\n1 - Cadastrar Usuário")
        print("2 - Login")
        print("3 - Sair")
        opcao = input("Escolha uma opção: ").strip()
        if opcao == '1':
            cadastrar_usuario()
        elif opcao == '2':
            usuario = login()
            if usuario:
                menu_usuario(usuario)
        elif opcao == '3':
            print("Encerrando...")
            break
        else:
            print("Opção inválida! Tente novamente.")

def menu_usuario(usuario):
    while True:
        print(f"\nLogado como: {usuario['username']}")
        print("1 - Fazer uma postagem")
        print("2 - Ver postagens")
        print("3 - Criar grupo")
        print("4 - Entrar em grupo")
        print("5 - Acessar grupo")
        print("6 - Logout")
        opcao = input("Escolha uma opção: ").strip()
        if opcao == '1':
            publicar(usuario)
        elif opcao == '2':
            listar_postagens()
        elif opcao == '3':
            criar_grupo(usuario)
        elif opcao == '4':
            entrar_grupo(usuario)
        elif opcao == '5':
            mensagens_grupo(usuario)
        elif opcao == '6':
            print(f"Logout de {usuario['username']} realizado.")
            break
        else:
            print("Opção inválida! Tente novamente.")

if __name__ == "__main__":
    menu()
    conn.close()