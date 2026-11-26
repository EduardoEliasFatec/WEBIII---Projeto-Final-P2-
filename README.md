# Loja Django — WEB III

Projeto Django com: Home, Quem Somos (Supabase), Produtos (banco local + API externa + compra),
Contato, login/cadastro/recuperação de senha, Dashboard, Editar Perfil, Alterar Senha, Contatos,
Serviços (CRUD + filtros + estatísticas), Equipe (CRUD no Supabase), Meus Pedidos e Relatórios (Chart.js).

- **Banco local:** SQLite (ou Postgres via `DATABASE_URL`) — usuários, serviços, pedidos, contatos.
- **Banco remoto:** Supabase — tabela `integrantes`.
- **API externa:** https://api.tvmaze.com/shows?page=0
- **Acesso:** administrador → `/admin/`; cliente → `/login/dashboard/`. Compra e áreas internas exigem login.

