from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from database import conectar


hasher = PasswordHasher()


def autenticar_usuario(email, senha):
    """
    Verifica as credenciais de um usuário.

    Retorna os dados do usuário se o login for válido.
    Retorna None se as credenciais forem inválidas.
    """

    if not email or not senha:
        return None

    # Busca o usuário pelo e-mail
    with conectar() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    id,
                    email,
                    senha_hash,
                    tipo_usuario,
                    ativo
                FROM Usuario
                WHERE LOWER(email) = LOWER(%s);
                """,
                (email.strip(),)
            )

            usuario = cursor.fetchone()

    # Verifica se o e-mail existe
    if usuario is None:
        return None

    id_usuario, email_db, senha_hash, tipo_usuario, ativo = usuario

    # Impede o login de contas desativadas
    if not ativo:
        return None

    # Compara a senha digitada com o hash armazenado
    try:
        hasher.verify(senha_hash, senha)
    except VerificationError:
        return None

    # Retorna somente os dados necessários
    return {
        "id": id_usuario,
        "email": email_db,
        "tipo_usuario": tipo_usuario
    }

def cadastrar_jogador(email, senha, nickname, nomejogador):
    """
    Cadastra um usuário do tipo jogador e seu perfil.
    Retorna o ID do novo usuário.
    """

    email = email.strip().lower()
    nickname = nickname.strip()
    nomejogador = nomejogador.strip()

    # Validações
    if not email or "@" not in email:
        raise ValueError("Informe um e-mail válido.")

    if len(senha) < 8:
        raise ValueError("A senha deve ter pelo menos 8 caracteres.")

    if not nickname or not nomejogador:
        raise ValueError("Preencha todos os campos.")

    # Gera o hash da senha
    senha_hash = hasher.hash(senha)

    # Cria os dois registros na mesma transação
    with conectar() as conn:
        with conn.cursor() as cursor:

            # Cria o usuário
            cursor.execute(
                """
                INSERT INTO Usuario
                    (email, senha_hash, tipo_usuario, ativo)
                VALUES
                    (%s, %s, 'jogador', TRUE)
                RETURNING id;
                """,
                (email, senha_hash)
            )

            usuario_id = cursor.fetchone()[0]

            # Cria o perfil do jogador
            cursor.execute(
                """
                INSERT INTO Jogador
                    (nickname, nomejogador, datacriacao, usuario_id)
                VALUES
                    (%s, %s, CURRENT_DATE, %s);
                """,
                (nickname, nomejogador, usuario_id)
            )

    return usuario_id

def cadastrar_distribuidor(email, senha, nomedistribuidor, admin_id):
    """
    Cadastra um distribuidor.
    Exige que o usuário responsável seja um superusuário ativo.
    """

    email = email.strip().lower()
    nomedistribuidor = nomedistribuidor.strip()

    if not email or "@" not in email:
        raise ValueError("Informe um e-mail válido.")

    if len(senha) < 8:
        raise ValueError("A senha deve ter pelo menos 8 caracteres.")

    if not nomedistribuidor:
        raise ValueError("Informe o nome do distribuidor.")

    senha_hash = hasher.hash(senha)

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Confere se quem está cadastrando é superusuário ativo
            cursor.execute(
                """
                SELECT tipo_usuario, ativo
                FROM Usuario
                WHERE id = %s;
                """,
                (admin_id,)
            )

            administrador = cursor.fetchone()

            if (
                administrador is None
                or administrador[0] != "superusuario"
                or not administrador[1]
            ):
                raise PermissionError(
                    "Apenas um superusuário ativo pode cadastrar distribuidores."
                )

            # Cria o usuário do distribuidor
            cursor.execute(
                """
                INSERT INTO Usuario
                    (email, senha_hash, tipo_usuario, ativo)
                VALUES
                    (%s, %s, 'distribuidor', TRUE)
                RETURNING id;
                """,
                (email, senha_hash)
            )

            usuario_id = cursor.fetchone()[0]

            # Cria o perfil do distribuidor
            cursor.execute(
                """
                INSERT INTO Distribuidor
                    (nomedistribuidor, datacriacao, usuario_id)
                VALUES
                    (%s, CURRENT_DATE, %s);
                """,
                (nomedistribuidor, usuario_id)
            )

    return usuario_id

def listar_usuarios(admin_id):
    """Retorna todos os usuários, somente para superusuários ativos."""

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT tipo_usuario, ativo
                FROM Usuario
                WHERE id = %s;
                """,
                (admin_id,)
            )

            admin = cursor.fetchone()

            if admin is None or admin[0] != "superusuario" or not admin[1]:
                raise PermissionError("Acesso permitido somente ao superusuário.")

            cursor.execute(
                """
                SELECT id, email, tipo_usuario, ativo
                FROM Usuario
                ORDER BY id;
                """
            )

            usuarios = cursor.fetchall()

    return [
        {
            "id": u[0],
            "email": u[1],
            "tipo_usuario": u[2],
            "ativo": u[3]
        }
        for u in usuarios
    ]


def alterar_status_usuario(admin_id, usuario_id, novo_status):
    """Ativa ou desativa uma conta, somente para superusuários ativos."""

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Verifica quem está realizando a operação
            cursor.execute(
                """
                SELECT tipo_usuario, ativo
                FROM Usuario
                WHERE id = %s;
                """,
                (admin_id,)
            )

            admin = cursor.fetchone()

            if admin is None or admin[0] != "superusuario" or not admin[1]:
                raise PermissionError("Acesso permitido somente ao superusuário.")

            # Impede que o administrador desative a própria conta
            if admin_id == usuario_id and not novo_status:
                raise ValueError("Você não pode desativar sua própria conta.")

            # Consulta a conta que será modificada
            cursor.execute(
                """
                SELECT tipo_usuario, ativo
                FROM Usuario
                WHERE id = %s;
                """,
                (usuario_id,)
            )

            alvo = cursor.fetchone()

            if alvo is None:
                raise ValueError("Usuário não encontrado.")

            # Impede a desativação do último superusuário ativo
            if (
                alvo[0] == "superusuario"
                and alvo[1]
                and not novo_status
            ):
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM Usuario
                    WHERE tipo_usuario = 'superusuario'
                    AND ativo = TRUE;
                    """
                )

                total_superusuarios = cursor.fetchone()[0]

                if total_superusuarios <= 1:
                    raise ValueError(
                        "Não é possível desativar o último superusuário ativo."
                    )

            # Atualiza o estado da conta
            cursor.execute(
                """
                UPDATE Usuario
                SET ativo = %s
                WHERE id = %s;
                """,
                (novo_status, usuario_id)
            )


def cadastrar_jogo(
    titulo,
    genero,
    preco,
    desconto,
    data_lancamento,
    distribuidor_usuario_id,
    nome_comunidade
):
    if not titulo or not genero:
        raise ValueError("Título e gênero são obrigatórios.")

    if not nome_comunidade or not nome_comunidade.strip():
        raise ValueError("O nome da comunidade é obrigatório.")

    if preco < 0:
        raise ValueError("O preço não pode ser negativo.")

    if not 0 <= desconto <= 100:
        raise ValueError("O desconto deve estar entre 0 e 100.")

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Verifica se o usuário é um distribuidor
            cursor.execute("""
                SELECT id
                FROM Distribuidor
                WHERE usuario_id = %s
            """, (distribuidor_usuario_id,))

            distribuidor = cursor.fetchone()

            if distribuidor is None:
                raise PermissionError(
                    "Usuário não possui perfil de distribuidor."
                )

            distribuidor_id = distribuidor[0]

            # Cadastra o jogo
            cursor.execute("""
                INSERT INTO Jogo (
                    titulo,
                    genero,
                    preco,
                    desconto,
                    datalancamento,
                    distribuidor_id
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id;
            """, (
                titulo,
                genero,
                preco,
                desconto,
                data_lancamento,
                distribuidor_id
            ))

            jogo_id = cursor.fetchone()[0]

            # Cadastra a comunidade vinculada ao jogo
            cursor.execute("""
                INSERT INTO Comunidade (
                    nomecomunidade,
                    jogo_id
                )
                VALUES (%s, %s);
            """, (
                nome_comunidade.strip(),
                jogo_id
            ))

            return jogo_id

def listar_jogos_distribuidor(usuario_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Verifica se o usuário é um distribuidor ativo
            cursor.execute("""
                SELECT id
                FROM Usuario
                WHERE id = %s
                  AND tipo_usuario = 'distribuidor'
                  AND ativo = TRUE
            """, (usuario_id,))

            usuario = cursor.fetchone()

            if usuario is None:
                raise PermissionError(
                    "Acesso permitido apenas a distribuidores ativos."
                )

            # Busca somente os jogos desse distribuidor
            cursor.execute("""
                SELECT
                    j.id,
                    j.titulo,
                    j.genero,
                    j.preco,
                    j.desconto,
                    j.datalancamento
                FROM Jogo j
                JOIN Distribuidor d
                    ON d.id = j.distribuidor_id
                WHERE d.usuario_id = %s
                ORDER BY j.id DESC;
            """, (usuario_id,))

            resultados = cursor.fetchall()

            # Converte os resultados em uma lista de dicionários
            colunas = [coluna.name for coluna in cursor.description]

            jogos = [
                dict(zip(colunas, linha))
                for linha in resultados
            ]

            return jogos

def editar_jogo(
    usuario_id,
    jogo_id,
    titulo,
    genero,
    preco,
    desconto,
    data_lancamento
):
    if not titulo or not titulo.strip():
        raise ValueError("O título é obrigatório.")

    if not genero or not genero.strip():
        raise ValueError("O gênero é obrigatório.")

    if preco < 0:
        raise ValueError("O preço não pode ser negativo.")

    if not 0 <= desconto <= 100:
        raise ValueError("O desconto deve estar entre 0 e 100.")

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                UPDATE Jogo j
                SET
                    titulo = %s,
                    genero = %s,
                    preco = %s,
                    desconto = %s,
                    datalancamento = %s
                FROM Distribuidor d
                JOIN Usuario u ON u.id = d.usuario_id
                WHERE j.id = %s
                  AND j.distribuidor_id = d.id
                  AND d.usuario_id = %s
                  AND u.tipo_usuario = 'distribuidor'
                  AND u.ativo = TRUE;
            """, (
                titulo.strip(),
                genero.strip(),
                preco,
                desconto,
                data_lancamento,
                jogo_id,
                usuario_id
            ))

            if cursor.rowcount == 0:
                raise PermissionError(
                    "Jogo não encontrado ou não pertence a este distribuidor."
                )

            return True

def excluir_jogo(usuario_id, jogo_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                DELETE FROM Jogo j
                USING Distribuidor d, Usuario u
                WHERE j.id = %s
                  AND j.distribuidor_id = d.id
                  AND d.usuario_id = %s
                  AND u.id = d.usuario_id
                  AND u.tipo_usuario = 'distribuidor'
                  AND u.ativo = TRUE;
            """, (jogo_id, usuario_id))

            if cursor.rowcount == 0:
                raise PermissionError(
                    "Jogo não encontrado ou não pertence a este distribuidor."
                )

            return True
            
def adicionar_jogo_biblioteca(usuario_id, jogo_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Verifica se o usuário é um jogador ativo
            cursor.execute("""
                SELECT j.id
                FROM Jogador j
                JOIN Usuario u ON u.id = j.usuario_id
                WHERE u.id = %s
                  AND u.tipo_usuario = 'jogador'
                  AND u.ativo = TRUE
            """, (usuario_id,))

            jogador = cursor.fetchone()

            if jogador is None:
                raise PermissionError(
                    "Acesso permitido apenas a jogadores ativos."
                )

            nick_id = jogador[0]

            # Verifica se o jogo existe
            cursor.execute("""
                SELECT id
                FROM Jogo
                WHERE id = %s
            """, (jogo_id,))

            if cursor.fetchone() is None:
                raise ValueError("Jogo não encontrado.")

            # Verifica se o jogo já está na biblioteca
            cursor.execute("""
                SELECT 1
                FROM Biblioteca
                WHERE nick_id = %s
                  AND jogo_id = %s
            """, (nick_id, jogo_id))

            if cursor.fetchone() is not None:
                raise ValueError(
                    "Este jogo já está na sua biblioteca."
                )

            # Adiciona o jogo à biblioteca
            cursor.execute("""
                INSERT INTO Biblioteca (
                    nick_id,
                    jogo_id,
                    dataaquisicao
                )
                VALUES (%s, %s, CURRENT_DATE)
            """, (nick_id, jogo_id))

            return True
            
def remover_jogo_biblioteca(usuario_id, jogo_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Verifica se o usuário é um jogador ativo
            cursor.execute("""
                SELECT j.id
                FROM Jogador j
                JOIN Usuario u ON u.id = j.usuario_id
                WHERE u.id = %s
                  AND u.tipo_usuario = 'jogador'
                  AND u.ativo = TRUE
            """, (usuario_id,))

            jogador = cursor.fetchone()

            if jogador is None:
                raise PermissionError(
                    "Acesso permitido apenas a jogadores ativos."
                )

            nick_id = jogador[0]

            # Remove somente o relacionamento da biblioteca
            cursor.execute("""
                DELETE FROM Biblioteca
                WHERE nick_id = %s
                  AND jogo_id = %s
            """, (nick_id, jogo_id))

            if cursor.rowcount == 0:
                raise ValueError(
                    "Este jogo não está na sua biblioteca."
                )

            return True
            
def listar_catalogo_jogos(usuario_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Verifica se o usuário é um jogador ativo
            cursor.execute("""
                SELECT j.id
                FROM Jogador j
                JOIN Usuario u ON u.id = j.usuario_id
                WHERE u.id = %s
                  AND u.tipo_usuario = 'jogador'
                  AND u.ativo = TRUE
            """, (usuario_id,))

            jogador = cursor.fetchone()

            if jogador is None:
                raise PermissionError(
                    "Acesso permitido apenas a jogadores ativos."
                )

            nick_id = jogador[0]

            # Busca jogos que ainda não estão na biblioteca
            cursor.execute("""
                SELECT
                    j.id,
                    j.titulo,
                    j.genero,
                    j.preco,
                    j.desconto,
                    j.datalancamento
                FROM Jogo j
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM Biblioteca b
                    WHERE b.jogo_id = j.id
                      AND b.nick_id = %s
                )
                ORDER BY j.titulo;
            """, (nick_id,))

            resultados = cursor.fetchall()

            colunas = [coluna.name for coluna in cursor.description]

            jogos = [
                dict(zip(colunas, linha))
                for linha in resultados
            ]

            return jogos
            
def listar_biblioteca_jogador(usuario_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Verifica se o usuário é um jogador ativo
            cursor.execute("""
                SELECT j.id
                FROM Jogador j
                JOIN Usuario u ON u.id = j.usuario_id
                WHERE u.id = %s
                  AND u.tipo_usuario = 'jogador'
                  AND u.ativo = TRUE
            """, (usuario_id,))

            jogador = cursor.fetchone()

            if jogador is None:
                raise PermissionError(
                    "Acesso permitido apenas a jogadores ativos."
                )

            nick_id = jogador[0]

            # Busca os jogos pertencentes à biblioteca
            cursor.execute("""
                SELECT
                    j.id,
                    j.titulo,
                    j.genero,
                    j.preco,
                    j.desconto,
                    j.datalancamento,
                    b.dataaquisicao,
                    b.tempojogo
                FROM Biblioteca b
                JOIN Jogo j ON j.id = b.jogo_id
                WHERE b.nick_id = %s
                ORDER BY j.titulo;
            """, (nick_id,))

            resultados = cursor.fetchall()

            colunas = [coluna.name for coluna in cursor.description]

            jogos = [
                dict(zip(colunas, linha))
                for linha in resultados
            ]

            return jogos
            

def criar_postagem(usuario_id, comunidade_id, titulo, conteudo):
    if not titulo or not titulo.strip():
        raise ValueError("O título é obrigatório.")

    if not conteudo or not conteudo.strip():
        raise ValueError("O conteúdo é obrigatório.")

    with conectar() as conn:
        with conn.cursor() as cursor:

            # Verifica se o usuário está ativo e identifica seu tipo.
            cursor.execute("""
                SELECT tipo_usuario
                FROM Usuario
                WHERE id = %s
                  AND ativo = TRUE;
            """, (usuario_id,))

            usuario = cursor.fetchone()

            if usuario is None:
                raise PermissionError("Usuário inválido ou inativo.")

            tipo_usuario = usuario[0]

            if tipo_usuario == "jogador":

                # Obtém o ID do jogador.
                cursor.execute("""
                    SELECT id
                    FROM Jogador
                    WHERE usuario_id = %s;
                """, (usuario_id,))

                jogador = cursor.fetchone()

                if jogador is None:
                    raise PermissionError("Jogador não encontrado.")

                nick_id = jogador[0]

                # Verifica se o jogo da comunidade está na biblioteca.
                cursor.execute("""
                    SELECT 1
                    FROM Biblioteca b
                    JOIN Comunidade c ON c.jogo_id = b.jogo_id
                    WHERE b.nick_id = %s
                      AND c.id = %s;
                """, (nick_id, comunidade_id))

                if cursor.fetchone() is None:
                    raise PermissionError(
                        "Você só pode publicar em comunidades "
                        "de jogos presentes na sua biblioteca."
                    )

                cursor.execute("""
                    INSERT INTO Postagem (
                        titulo,
                        datapublicacao,
                        comunidade_id,
                        nick_id,
                        "conteudo"
                    )
                    VALUES (%s, CURRENT_DATE, %s, %s, %s);
                """, (
                    titulo.strip(),
                    comunidade_id,
                    nick_id,
                    conteudo.strip()
                ))

            elif tipo_usuario == "distribuidor":

                # Obtém o ID do distribuidor.
                cursor.execute("""
                    SELECT id
                    FROM Distribuidor
                    WHERE usuario_id = %s;
                """, (usuario_id,))

                distribuidor = cursor.fetchone()

                if distribuidor is None:
                    raise PermissionError("Distribuidor não encontrado.")

                distribuidor_id = distribuidor[0]

                # Verifica se a comunidade pertence a um jogo
                # cadastrado por este distribuidor.
                cursor.execute("""
                    SELECT 1
                    FROM Comunidade c
                    JOIN Jogo j ON j.id = c.jogo_id
                    WHERE c.id = %s
                      AND j.distribuidor_id = %s;
                """, (comunidade_id, distribuidor_id))

                if cursor.fetchone() is None:
                    raise PermissionError(
                        "Você só pode publicar nas comunidades "
                        "dos seus próprios jogos."
                    )

                cursor.execute("""
                    INSERT INTO Postagem (
                        titulo,
                        datapublicacao,
                        comunidade_id,
                        distribuidor_id,
                        "conteudo"
                    )
                    VALUES (%s, CURRENT_DATE, %s, %s, %s);
                """, (
                    titulo.strip(),
                    comunidade_id,
                    distribuidor_id,
                    conteudo.strip()
                ))

            else:
                raise PermissionError(
                    "Este tipo de usuário não pode criar postagens."
                )

            return True
            

def editar_postagem(usuario_id, postagem_id, titulo, conteudo):

    if not titulo or not titulo.strip():
        raise ValueError("O título é obrigatório.")

    if not conteudo or not conteudo.strip():
        raise ValueError("O conteúdo é obrigatório.")

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT tipo_usuario
                FROM Usuario
                WHERE id = %s
                  AND ativo = TRUE;
            """, (usuario_id,))

            usuario = cursor.fetchone()

            if usuario is None:
                raise PermissionError("Usuário inválido ou inativo.")

            tipo_usuario = usuario[0]

            if tipo_usuario == "jogador":

                cursor.execute("""
                    UPDATE Postagem p
                    SET
                        titulo = %s,
                        "conteudo" = %s
                    FROM Jogador j
                    WHERE p.id = %s
                      AND p.nick_id = j.id
                      AND j.usuario_id = %s;
                """, (
                    titulo.strip(),
                    conteudo.strip(),
                    postagem_id,
                    usuario_id
                ))

            elif tipo_usuario == "distribuidor":

                cursor.execute("""
                    UPDATE Postagem p
                    SET
                        titulo = %s,
                        "conteudo" = %s
                    FROM Distribuidor d
                    WHERE p.id = %s
                      AND p.distribuidor_id = d.id
                      AND d.usuario_id = %s;
                """, (
                    titulo.strip(),
                    conteudo.strip(),
                    postagem_id,
                    usuario_id
                ))

            else:
                raise PermissionError(
                    "Este tipo de usuário não pode editar postagens."
                )

            if cursor.rowcount == 0:
                raise PermissionError(
                    "Postagem não encontrada ou não pertence a você."
                )

            return True


def excluir_postagem(usuario_id, postagem_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT tipo_usuario
                FROM Usuario
                WHERE id = %s
                  AND ativo = TRUE;
            """, (usuario_id,))

            usuario = cursor.fetchone()

            if usuario is None:
                raise PermissionError("Usuário inválido ou inativo.")

            tipo_usuario = usuario[0]

            if tipo_usuario == "jogador":

                cursor.execute("""
                    DELETE FROM Postagem p
                    USING Jogador j
                    WHERE p.id = %s
                      AND p.nick_id = j.id
                      AND j.usuario_id = %s;
                """, (postagem_id, usuario_id))

            elif tipo_usuario == "distribuidor":

                cursor.execute("""
                    DELETE FROM Postagem p
                    USING Distribuidor d
                    WHERE p.id = %s
                      AND p.distribuidor_id = d.id
                      AND d.usuario_id = %s;
                """, (postagem_id, usuario_id))

            else:
                raise PermissionError(
                    "Este tipo de usuário não pode excluir postagens."
                )

            if cursor.rowcount == 0:
                raise PermissionError(
                    "Postagem não encontrada ou não pertence a você."
                )

            return True


def listar_postagens_usuario(usuario_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT tipo_usuario
                FROM Usuario
                WHERE id = %s
                  AND ativo = TRUE;
            """, (usuario_id,))

            usuario = cursor.fetchone()

            if usuario is None:
                raise PermissionError("Usuário inválido ou inativo.")

            tipo_usuario = usuario[0]

            if tipo_usuario == "jogador":

                cursor.execute("""
                    SELECT
                        p.id,
                        p.titulo,
                        p."conteudo",
                        p.datapublicacao,
                        c.nomecomunidade,
                        j.titulo AS jogo
                    FROM Postagem p
                    LEFT JOIN Comunidade c
                        ON c.id = p.comunidade_id
                    LEFT JOIN Jogo j
                        ON j.id = c.jogo_id
                    JOIN Jogador jog
                        ON jog.id = p.nick_id
                    WHERE jog.usuario_id = %s
                    ORDER BY p.datapublicacao DESC, p.id DESC;
                """, (usuario_id,))

            elif tipo_usuario == "distribuidor":

                cursor.execute("""
                    SELECT
                        p.id,
                        p.titulo,
                        p."conteudo",
                        p.datapublicacao,
                        c.nomecomunidade,
                        j.titulo AS jogo
                    FROM Postagem p
                    LEFT JOIN Comunidade c
                        ON c.id = p.comunidade_id
                    LEFT JOIN Jogo j
                        ON j.id = c.jogo_id
                    JOIN Distribuidor d
                        ON d.id = p.distribuidor_id
                    WHERE d.usuario_id = %s
                    ORDER BY p.datapublicacao DESC, p.id DESC;
                """, (usuario_id,))

            else:
                raise PermissionError(
                    "Este tipo de usuário não possui postagens."
                )

            colunas = [desc[0] for desc in cursor.description]

            return [
                dict(zip(colunas, linha))
                for linha in cursor.fetchall()
            ]


def listar_comunidades_jogador(usuario_id):

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    c.id,
                    c.nomecomunidade,
                    j.titulo AS jogo
                FROM Jogador jog
                JOIN Usuario u ON u.id = jog.usuario_id
                JOIN Biblioteca b ON b.nick_id = jog.id
                JOIN Jogo j ON j.id = b.jogo_id
                JOIN Comunidade c ON c.jogo_id = j.id
                WHERE u.id = %s
                  AND u.tipo_usuario = 'jogador'
                  AND u.ativo = TRUE
                ORDER BY j.titulo;
            """, (usuario_id,))

            colunas = [desc[0] for desc in cursor.description]

            return [
                dict(zip(colunas, linha))
                for linha in cursor.fetchall()
            ]

