
import streamlit as st
from psycopg.errors import UniqueViolation

from auth import (
    autenticar_usuario,
    cadastrar_jogador,
    cadastrar_distribuidor,
    listar_usuarios,
    alterar_status_usuario,
    cadastrar_jogo,
    listar_jogos_distribuidor,
    editar_jogo,
    excluir_jogo,
    listar_catalogo_jogos,
    listar_biblioteca_jogador,
    adicionar_jogo_biblioteca,
    remover_jogo_biblioteca,
    criar_postagem,
    editar_postagem,
    excluir_postagem,
    listar_postagens_usuario,
    listar_comunidades_jogador
)
st.set_page_config(
    page_title="Plataforma de Jogos",
    page_icon="🎮",
    layout="wide"
)

if "usuario" not in st.session_state:
    st.session_state.usuario = None


def tela_login():
    st.title("🎮 Plataforma de Jogos")

    opcao = st.radio(
        "Acesso",
        ["Entrar", "Criar conta"],
        horizontal=True
    )

    if opcao == "Entrar":

        st.subheader("Login")

        with st.form("form_login"):
            email = st.text_input("E-mail")
            senha = st.text_input("Senha", type="password")

            enviado = st.form_submit_button("Entrar")

            if enviado:
                usuario = autenticar_usuario(email, senha)

                if usuario:
                    st.session_state.usuario = usuario
                    st.rerun()
                else:
                    st.error("E-mail ou senha inválidos.")

    else:

        st.subheader("Criar conta de jogador")

        with st.form("form_cadastro"):
            nome = st.text_input("Nome completo")
            nickname = st.text_input("Nickname")
            email = st.text_input("E-mail")
            senha = st.text_input("Senha", type="password")
            confirmar_senha = st.text_input(
                "Confirme sua senha",
                type="password"
            )

            enviado = st.form_submit_button("Cadastrar")

            if enviado:

                if senha != confirmar_senha:
                    st.error("As senhas não coincidem.")

                else:
                    try:
                        usuario_id = cadastrar_jogador(
                            email,
                            senha,
                            nickname,
                            nome
                        )

                        st.success(
                            f"Cadastro realizado! ID: {usuario_id}. "
                            "Agora você pode entrar."
                        )

                    except ValueError as erro:
                        st.error(str(erro))

                    except UniqueViolation:
                        st.error(
                            "Já existe um registro com um dos "
                            "valores informados."
                        )

                    except Exception:
                        st.error(
                            "Não foi possível realizar o cadastro."
                        )


def tela_principal():
    usuario = st.session_state.usuario

    st.title("Plataforma de Jogos")
    st.write(f"Bem-vindo, {usuario['email']}!")
    st.write(f"Tipo de usuário: {usuario['tipo_usuario']}")

    
    if usuario["tipo_usuario"] == "superusuario":

        st.subheader("Painel do Superusuário")

        st.header("Cadastrar distribuidor")

        with st.form("form_distribuidor"):

            nome = st.text_input("Nome da distribuidora")
            email = st.text_input("E-mail de acesso")
            senha = st.text_input("Senha", type="password")
            confirmar_senha = st.text_input(
                "Confirme a senha",
                type="password"
            )

            enviado = st.form_submit_button("Cadastrar distribuidor")

            if enviado:

                if senha != confirmar_senha:
                    st.error("As senhas não coincidem.")

                else:
                    try:
                        novo_id = cadastrar_distribuidor(
                            email,
                            senha,
                            nome,
                            usuario["id"]
                        )

                        st.success(
                            f"Distribuidor cadastrado! ID do usuário: {novo_id}"
                        )

                    except ValueError as erro:
                        st.error(str(erro))

                    except PermissionError as erro:
                        st.error(str(erro))

                    except UniqueViolation:
                        st.error(
                            "Já existe um usuário cadastrado com esse e-mail."
                        )

                    except Exception:
                        st.error(
                            "Não foi possível cadastrar o distribuidor."
                        )
        
        st.divider()

        st.header("Gerenciamento de usuários")

        try:
            usuarios = listar_usuarios(usuario["id"])

            # Exibe a lista de usuários
            st.subheader("Usuários cadastrados")

            st.dataframe(
                usuarios,
                use_container_width=True,
                hide_index=True
            )

            # Seleciona uma conta para modificar
            st.subheader("Alterar situação de uma conta")

            if usuarios:
                usuario_selecionado = st.selectbox(
                    "Selecione o usuário",
                    usuarios,
                    format_func=lambda u: (
                        f"{u['id']} - {u['email']} "
                        f"({u['tipo_usuario']})"
                    )
                )

                st.write(
                    "Situação atual:",
                    "Ativo" if usuario_selecionado["ativo"]
                    else "Inativo"
                )

                acao = st.radio(
                    "Escolha uma ação",
                    ["Desativar conta", "Reativar conta"],
                    horizontal=True
                )

                if st.button("Confirmar alteração"):

                    novo_status = (acao == "Reativar conta")

                    try:
                        alterar_status_usuario(
                            usuario["id"],
                            usuario_selecionado["id"],
                            novo_status
                        )

                        st.success("Situação da conta atualizada!")
                        st.rerun()

                    except (ValueError, PermissionError) as erro:
                        st.error(str(erro))

        except PermissionError as erro:
            st.error(str(erro))

        except Exception:
            st.error("Não foi possível carregar os usuários.")



    elif usuario["tipo_usuario"] == "distribuidor":

        st.header("Painel do Distribuidor")

        st.subheader("Cadastrar novo jogo")

        with st.form("form_cadastro_jogo"):

            titulo = st.text_input("Título do jogo")

            genero = st.text_input("Gênero")

            preco = st.number_input(
                "Preço (R$)",
                min_value=0.0,
                value=0.0,
                step=1.0,
                format="%.2f"
            )

            desconto = st.number_input(
                "Desconto (%)",
                min_value=0,
                max_value=100,
                value=0,
                step=1
            )

            data_lancamento = st.date_input(
                "Data de lançamento"
            )
            
            st.subheader("Comunidade do jogo")
            nome_comunidade = st.text_input(
                "Nome da comunidade"
            )           

            enviar = st.form_submit_button("Cadastrar jogo")

            if enviar:
                try:
                    jogo_id = cadastrar_jogo(
                        titulo=titulo,
                        genero=genero,
                        preco=preco,
                        desconto=desconto,
                        data_lancamento=data_lancamento,
                        distribuidor_usuario_id=usuario["id"],
                        nome_comunidade=nome_comunidade
                    )

                    st.success(
                        f"Jogo cadastrado com sucesso! ID: {jogo_id}"
                    )

                except ValueError as e:
                    st.warning(str(e))

                except PermissionError as e:
                    st.error(str(e))

                except Exception as e:
                    st.error(f"Erro ao cadastrar jogo: {e}")
            
        st.divider()

        st.subheader("Meus jogos cadastrados")

        try:
            jogos = listar_jogos_distribuidor(usuario["id"])

            if jogos:
                st.dataframe(
                    jogos,
                    use_container_width=True,
                    hide_index=True
                )

                st.write(f"Total de jogos cadastrados: {len(jogos)}")

                st.divider()

                st.subheader("Editar jogo cadastrado")

                jogo_selecionado = st.selectbox(
                    "Selecione o jogo:",
                    jogos,
                    format_func=lambda jogo: jogo["titulo"]
                )

                with st.form("form_editar_jogo"):

                    titulo = st.text_input(
                        "Título do jogo",
                        value=jogo_selecionado["titulo"]
                    )

                    genero = st.text_input(
                        "Gênero",
                        value=jogo_selecionado["genero"]
                    )

                    preco = st.number_input(
                        "Preço (R$)",
                        min_value=0.0,
                        value=float(jogo_selecionado["preco"]),
                        step=1.0,
                        format="%.2f"
                    )

                    desconto = st.number_input(
                        "Desconto (%)",
                        min_value=0,
                        max_value=100,
                        value=int(jogo_selecionado["desconto"]),
                        step=1
                    )

                    data_lancamento = st.date_input(
                        "Data de lançamento",
                        value=jogo_selecionado["datalancamento"]
                    )

                    salvar = st.form_submit_button("Salvar alterações")

                    if salvar:
                        try:
                            editar_jogo(
                                usuario_id=usuario["id"],
                                jogo_id=jogo_selecionado["id"],
                                titulo=titulo,
                                genero=genero,
                                preco=preco,
                                desconto=desconto,
                                data_lancamento=data_lancamento
                            )

                            st.success("Jogo atualizado com sucesso!")
                            st.rerun()

                        except ValueError as e:
                            st.warning(str(e))

                        except PermissionError as e:
                            st.error(str(e))

                        except Exception as e:
                            st.error(f"Erro ao editar jogo: {e}")
                            
                
                st.divider()

                st.subheader("Excluir jogo cadastrado")

                jogo_excluir = st.selectbox(
                    "Selecione o jogo que deseja excluir:",
                    jogos,
                    format_func=lambda jogo: jogo["titulo"],
                    key="select_excluir_jogo"
                )

                confirmar_exclusao = st.checkbox(
                    "Confirmo que desejo excluir este jogo."
                )

                if st.button("Excluir jogo", type="primary"):

                    if confirmar_exclusao:
                        try:
                            excluir_jogo(
                                usuario_id=usuario["id"],
                                jogo_id=jogo_excluir["id"]
                            )

                            st.success("Jogo excluído com sucesso!")

                            st.rerun()

                        except PermissionError as e:
                            st.error(str(e))

                        except Exception as e:
                            st.error(f"Erro ao excluir jogo: {e}")

                    else:
                        st.warning("Confirme a exclusão antes de continuar.")


            else:
                st.info("Você ainda não cadastrou nenhum jogo.")

        except PermissionError as e:
            st.error(str(e))

        except Exception as e:
            st.error(f"Erro ao carregar seus jogos: {e}")




    elif usuario["tipo_usuario"] == "jogador":

        st.header("Painel do Jogador")

        st.subheader("Catálogo de jogos")

        try:
            catalogo = listar_catalogo_jogos(usuario["id"])

            if catalogo:
                st.dataframe(
                    catalogo,
                    use_container_width=True,
                    hide_index=True
                )

                st.write(f"Jogos disponíveis: {len(catalogo)}")

                st.divider()

                st.subheader("Adicionar jogo à biblioteca")

                jogo_adicionar = st.selectbox(
                    "Selecione um jogo:",
                    catalogo,
                    format_func=lambda jogo: jogo["titulo"],
                    key="select_adicionar_jogo"
                )

                if st.button("Adicionar à biblioteca"):

                    try:
                        adicionar_jogo_biblioteca(
                            usuario_id=usuario["id"],
                            jogo_id=jogo_adicionar["id"]
                        )

                        st.success(
                            "Jogo adicionado à sua biblioteca!"
                        )

                        st.rerun()

                    except ValueError as e:
                        st.warning(str(e))

                    except PermissionError as e:
                        st.error(str(e))

                    except Exception as e:
                        st.error(f"Erro ao adicionar jogo: {e}")

            else:
                st.info(
                    "Não existem jogos disponíveis para adicionar. "
                    "Todos os jogos cadastrados já estão na sua biblioteca."
                )

        except PermissionError as e:
            st.error(str(e))

        except Exception as e:
            st.error(f"Erro ao carregar catálogo: {e}")

        st.divider()

        st.subheader("Minha biblioteca")

        try:
            biblioteca = listar_biblioteca_jogador(usuario["id"])

            if biblioteca:

                st.dataframe(
                    biblioteca,
                    use_container_width=True,
                    hide_index=True
                )

                st.write(
                    f"Total de jogos na biblioteca: {len(biblioteca)}"
                )

                st.divider()

                st.subheader("Remover jogo da biblioteca")

                jogo_remover = st.selectbox(
                    "Selecione um jogo:",
                    biblioteca,
                    format_func=lambda jogo: jogo["titulo"],
                    key="select_remover_jogo"
                )

                confirmar_remocao = st.checkbox(
                    "Confirmo que desejo remover este jogo."
                )

                if st.button("Remover da biblioteca"):

                    if confirmar_remocao:

                        try:
                            remover_jogo_biblioteca(
                                usuario_id=usuario["id"],
                                jogo_id=jogo_remover["id"]
                            )

                            st.success(
                                "Jogo removido da sua biblioteca!"
                            )

                            st.rerun()

                        except ValueError as e:
                            st.warning(str(e))

                        except PermissionError as e:
                            st.error(str(e))

                        except Exception as e:
                            st.error(f"Erro ao remover jogo: {e}")

                    else:
                        st.warning(
                            "Confirme a remoção antes de continuar."
                        )

            else:
                st.info(
                    "Sua biblioteca está vazia. "
                    "Adicione jogos utilizando o catálogo acima."
                )

        except PermissionError as e:
            st.error(str(e))

        except Exception as e:
            st.error(f"Erro ao carregar biblioteca: {e}")

        
        st.divider()
        st.subheader("Minhas Postagens")

        # Criar postagem
        st.write("### Nova postagem")

        comunidades = listar_comunidades_jogador(usuario["id"])

        if comunidades:

            with st.form("form_criar_postagem"):
                comunidade = st.selectbox(
                    "Comunidade:",
                    comunidades,
                    format_func=lambda c: f"{c['nomecomunidade']} - {c['jogo']}"
                )

                titulo = st.text_input("Título:")
                conteudo = st.text_area("Conteudo:")

                publicar = st.form_submit_button("Publicar")

                if publicar:
                    try:
                        criar_postagem(
                            usuario_id=usuario["id"],
                            comunidade_id=comunidade["id"],
                            titulo=titulo,
                            conteudo=conteudo
                        )

                        st.success("Postagem publicada!")
                        st.rerun()

                    except (ValueError, PermissionError) as e:
                        st.error(str(e))

                    except Exception as e:
                        st.error(f"Erro ao publicar: {e}")

        else:
            st.info(
                "Você precisa ter jogos na biblioteca para publicar "
                "em suas comunidades."
            )

        st.divider()

        # Listar postagens existentes
        postagens = listar_postagens_usuario(usuario["id"])

        if postagens:

            st.write("### Suas publicações")

            for postagem in postagens:
                with st.expander(postagem["titulo"]):

                    st.write(f"**Jogo:** {postagem['jogo']}")
                    st.write(f"**Comunidade:** {postagem['nomecomunidade']}")
                    st.write(f"**Data:** {postagem['datapublicacao']}")
                    st.write(postagem["conteudo"])

            # Seleção para edição
            st.write("### Editar postagem")

            postagem_editar = st.selectbox(
                "Selecione a postagem:",
                postagens,
                format_func=lambda p: p["titulo"],
                key="jogador_editar_postagem"
            )

            with st.form("form_editar_postagem"):
                novo_titulo = st.text_input(
                    "Título:",
                    value=postagem_editar["titulo"]
                )

                novo_conteudo = st.text_area(
                    "Conteudo:",
                    value=postagem_editar["conteudo"]
                )

                salvar = st.form_submit_button("Salvar alterações")

                if salvar:
                    try:
                        editar_postagem(
                            usuario_id=usuario["id"],
                            postagem_id=postagem_editar["id"],
                            titulo=novo_titulo,
                            conteudo=novo_conteudo
                        )

                        st.success("Postagem atualizada!")
                        st.rerun()

                    except (ValueError, PermissionError) as e:
                        st.error(str(e))

                    except Exception as e:
                        st.error(f"Erro ao editar: {e}")

            # Seleção para exclusão
            st.write("### Excluir postagem")

            postagem_excluir = st.selectbox(
                "Selecione a postagem:",
                postagens,
                format_func=lambda p: p["titulo"],
                key="jogador_excluir_postagem"
            )

            confirmar = st.checkbox(
                "Confirmo que desejo excluir esta postagem.",
                key="confirmar_exclusao_postagem"
            )

            if st.button("Excluir postagem", key="botao_excluir_postagem"):

                if confirmar:
                    try:
                        excluir_postagem(
                            usuario_id=usuario["id"],
                            postagem_id=postagem_excluir["id"]
                        )

                        st.success("Postagem excluída!")
                        st.rerun()

                    except (ValueError, PermissionError) as e:
                        st.error(str(e))

                    except Exception as e:
                        st.error(f"Erro ao excluir: {e}")

                else:
                    st.warning("Confirme a exclusão antes de continuar.")

        else:
            st.info("Você ainda não publicou nada.")


    if st.button("Sair"):
        st.session_state.usuario = None
        st.rerun()


if st.session_state.usuario is None:
    tela_login()
else:
    tela_principal()

