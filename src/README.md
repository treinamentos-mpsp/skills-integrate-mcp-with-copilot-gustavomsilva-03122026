# API de Atividades da Mergington High School

Uma aplicação FastAPI super simples que permite aos estudantes visualizar e se inscrever em atividades extracurriculares.

## Funcionalidades

- Visualizar todas as atividades extracurriculares disponíveis
- Professores autenticados podem inscrever e remover estudantes de atividades

## Primeiros Passos

1. Instale as dependências:

   ```
   pip install fastapi uvicorn
   ```

2. Crie uma conta de professor (a senha será solicitada no terminal):

   ```
   python src/manage_teachers.py professor
   ```

   As credenciais ficam em `src/teachers.json`, fora do controle de versão. Use `TEACHERS_FILE` para escolher outro caminho; nesse caso, mantenha o arquivo fora do repositório. As senhas são armazenadas como hashes com salt.

3. Execute a aplicação a partir da raiz do projeto:

   ```
   uvicorn app:app --app-dir src --reload
   ```

4. Abra seu navegador e vá para:
   - Aplicação: http://localhost:8000/
   - Documentação da API: http://localhost:8000/docs
   - Documentação alternativa: http://localhost:8000/redoc

## Endpoints da API

| Método | Endpoint                                                          | Descrição                                                           |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Obter todas as atividades com seus detalhes e contagem atual de participantes |
| POST   | `/auth/login`                                                     | Iniciar sessão de professor com usuário e senha em JSON |
| GET    | `/auth/session`                                                   | Consultar o estado da sessão |
| POST   | `/auth/logout`                                                    | Encerrar a sessão |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Inscrever estudante (requer sessão) |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Remover inscrição (requer sessão) |

As sessões são mantidas em memória por até oito horas e são perdidas ao reiniciar o servidor. Configure HTTPS em produção para proteger as credenciais e os cookies em trânsito.

## Testes

```
python -m unittest discover -s tests
```

## Modelo de Dados

A aplicação usa um modelo de dados simples com identificadores significativos:

1. **Atividades** - Usa o nome da atividade como identificador:

   - Descrição
   - Cronograma
   - Número máximo de participantes permitidos
   - Lista de emails de estudantes que estão inscritos

2. **Estudantes** - Usa email como identificador:
   - Email

Todos os dados são armazenados na memória, o que significa que os dados serão resetados quando o servidor reiniciar.
