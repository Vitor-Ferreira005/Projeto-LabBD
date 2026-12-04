import getpass
import tomllib
from pathlib import Path

import psycopg
from argon2 import PasswordHasher
from psycopg.errors import UniqueViolation

from database import conectar


def obter_database_url():
    """
    Lê a URL de conexão do arquivo secrets.toml.
    """

    caminho = Path(__file__).parent / ".streamlit" / "secrets.toml"

    with open(caminho, "rb") as arquivo:
        secrets = tomllib.load(arquivo)

    return secrets["connections"]["postgresql"]["url"]


def criar_superusuario():

    print("=== Cadastro de Superusuario ===\n")

    # 1. Solicitar os dados
    email = input("E-mail: ").strip().lower()

    if not email or "@" not in email:
        print("E-mail inválido.")
        return

    senha = getpass.getpass("Senha: ")
    confirmacao = getpass.getpass("Confirme a senha: ")

    if senha != confirmacao:
        print("As senhas não coincidem.")
        return

    if len(senha) < 8:
        print("A senha deve possuir pelo menos 8 caracteres.")
        return

    try:
        # 2. Gerar o hash da senha
        hasher = PasswordHasher()
        senha_hash = hasher.hash(senha)

        # 3. Obter a conexão
        database_url = obter_database_url()

        # 4. Inserir o usuário no banco
        with conectar(database_url) as conn:

            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO usuario
                        (email, senha_hash, tipo_usuario, ativo)
                    VALUES
                        (%s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (email, senha_hash, "superusuario", True)
                )

                novo_id = cursor.fetchone()[0]

        # 5. Informar o resultado
        print("\nSuperusuario criado com sucesso!")
        print(f"ID: {novo_id}")
        print(f"E-mail: {email}")
        print("Tipo: superusuario")

    except FileNotFoundError:
        print("Erro: arquivo secrets.toml não encontrado.")

    except KeyError:
        print("Erro: configuração da conexão não encontrada no secrets.toml.")

    except UniqueViolation:
        print("Erro: já existe um usuário cadastrado com esse e-mail.")

    except psycopg.Error as erro:
        print(f"Erro ao acessar o banco de dados: {erro}")


if __name__ == "__main__":
    criar_superusuario()

