import streamlit as st
import psycopg


def conectar(database_url=None):
    if database_url is None:
        database_url = st.secrets[
            "connections"
        ]["postgresql"]["url"]

    conn = psycopg.connect(
        database_url,
        connect_timeout=10
    )

    return conn
    
def executar_query(sql, parametros=None):
    """
    Executa uma consulta SQL que retorna dados.
    """

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute(sql, parametros)

            resultado = cursor.fetchall()

            return resultado


def executar_comando(sql, parametros=None):
    """
    Executa comandos SQL que modificam o banco.
    Exemplo: INSERT, UPDATE e DELETE.
    """

    with conectar() as conn:
        with conn.cursor() as cursor:

            cursor.execute(sql, parametros)

            return cursor.rowcount

