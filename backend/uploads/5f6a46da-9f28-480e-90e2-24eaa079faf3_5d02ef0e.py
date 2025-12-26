from flask import Flask, render_template_string, request, redirect, url_for, flash, session

app = Flask(__name__)
app.secret_key = "segredo"

# Banco de dados em memória
usuarios = {"admin": "1234"}  # Admin inicial
conteudos = []  # Lista de conteúdos postados
favoritos = {}  # Cada usuário terá sua lista de favoritos

HTML = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Site Local com Admin e Favoritos</title>
<style>
  body { margin:0; font-family:Arial,sans-serif; background:#2e2e2e; color:white; overflow-x:hidden; }
  #menu { position:fixed; top:0; left:-100%; width:10%; height:100vh; background:#1e1e1e; display:flex; flex-direction:column; padding:20px; transition:left 0.3s ease; z-index:999; }
  #menu button { margin:10px 0; background:none; color:white; border:none; cursor:pointer; text-align:left; font-size:16px; }
  #hamburger { position:fixed; top:10px; left:10px; font-size:24px; background:none; color:white; border:none; cursor:pointer; z-index:1000; }
  #login-btn { position:fixed; top:10px; right:10px; font-size:18px; background:none; color:white; border:1px solid white; padding:5px 10px; cursor:pointer; z-index:1000; }
  #content { margin-left:0; transition:margin-left 0.3s ease; padding:20px; }
  .menu-open #menu { left:0; }
  .menu-open #content { margin-left:10%; }

  /* Modal login */
  #login-modal { display:none; position:fixed; z-index:2000; left:0; top:0; width:100%; height:100%; background:rgba(0,0,0,0.7); justify-content:center; align-items:center; }
  #login-modal .modal-content { background:#1e1e1e; padding:20px; border-radius:8px; width:300px; }
  #login-modal input { width:100%; padding:5px; margin:5px 0; }
  #login-modal button { width:100%; padding:8px; margin-top:10px; cursor:pointer; }
  .tab-btns { display:flex; justify-content:space-around; margin-bottom:10px; }
  .tab-btns button { flex:1; margin:0 5px; }
  .tab-content { display:none; }
  .tab-content.active { display:block; }
  #admin-area { margin-top:20px; border-top:1px solid white; padding-top:10px; }

  /* Modal favoritos */
  #favoritos-modal { display:none; position:fixed; z-index:1500; left:0; top:0; width:100%; height:100%; background:rgba(0,0,0,0.95); color:white; padding:20px; overflow-y:auto; }
  #favoritos-modal h2 { margin-top:0; }
  #favoritos-modal button { margin:5px 0; }
</style>
</head>
<body>
<button id="hamburger">☰</button>
{% if 'usuario_logado' not in session %}
<button id="login-btn">Login</button>
{% else %}
<span style="position:fixed; top:12px; right:10px;">Olá {{ session['usuario_logado'] }}</span>
{% endif %}

<div id="menu">
  <button id="btn-favoritos">Favoritos</button>
  <button>Página 2</button>
  <button>Página 3</button>
  {% if session.get('usuario_logado') == 'admin' %}
    <button id="btn-postar">Postar</button>
  {% endif %}
</div>

<div id="content">
  <h1>Conteúdo Principal</h1>
  {% if conteudos %}
    <ul>
      {% for c in conteudos %}
        <li>
          {{ c }}
          {% if session.get('usuario_logado') %}
            <form style="display:inline;" method="POST" action="/adicionar-favorito">
              <input type="hidden" name="post" value="{{ c }}">
              <button type="submit">Adicionar aos favoritos</button>
            </form>
          {% endif %}
        </li>
      {% endfor %}
    </ul>
  {% else %}
    <p>Não há conteúdos postados ainda.</p>
  {% endif %}

  {% with messages = get_flashed_messages() %}
    {% if messages %}
      <ul>
      {% for msg in messages %}
        <li>{{ msg }}</li>
      {% endfor %}
      </ul>
    {% endif %}
  {% endwith %}
</div>

<!-- Modal login -->
<div id="login-modal">
  <div class="modal-content">
    <div class="tab-btns">
      <button id="tab-login-btn">Login</button>
      <button id="tab-register-btn">Cadastrar</button>
    </div>
    <div id="tab-login" class="tab-content active">
      <form method="POST" action="/login">
        <input type="text" name="usuario" placeholder="Usuário" required>
        <input type="password" name="senha" placeholder="Senha" required>
        <button type="submit">Entrar</button>
      </form>
      {% if session.get('usuario_logado') == 'admin' %}
        <div id="admin-area">
          <h3>Admin: Modificar login</h3>
          <form method="POST" action="/admin-modificar">
            <input type="text" name="novo_usuario" placeholder="Novo usuário" value="admin" required>
            <input type="password" name="nova_senha" placeholder="Nova senha" value="1234" required>
            <button type="submit">Salvar</button>
          </form>
        </div>
      {% endif %}
    </div>
    <div id="tab-register" class="tab-content">
      <form method="POST" action="/register">
        <input type="text" name="usuario" placeholder="Escolha o usuário" required>
        <input type="password" name="senha" placeholder="Senha" required>
        <input type="password" name="senha2" placeholder="Repita a senha" required>
        <button type="submit">Cadastrar</button>
      </form>
    </div>
  </div>
</div>

<!-- Modal favoritos -->
<div id="favoritos-modal">
  <h2>Seus Favoritos</h2>
  <div id="lista-favoritos">
    {% if session.get('usuario_logado') and favoritos.get(session.get('usuario_logado')) %}
      <ul>
      {% for f in favoritos[session.get('usuario_logado')] %}
        <li>{{ f }}</li>
      {% endfor %}
      </ul>
    {% else %}
      <p>Você não tem favoritos ainda.</p>
    {% endif %}
  </div>
  <button id="fechar-favoritos">Fechar</button>
</div>

<script>
const hamburger = document.getElementById('hamburger');
const body = document.body;
const loginBtn = document.getElementById('login-btn');
const modal = document.getElementById('login-modal');
const favoritosModal = document.getElementById('favoritos-modal');

hamburger.addEventListener('click', (event) => {
    event.stopPropagation();
    body.classList.toggle('menu-open');
});
document.addEventListener('click', function(event) {
    const menu = document.getElementById('menu');
    if (!menu.contains(event.target) && !hamburger.contains(event.target)) {
        body.classList.remove('menu-open');
    }
});

if(loginBtn){
    loginBtn.addEventListener('click', (event) => {
        event.stopPropagation();
        modal.style.display = 'flex';
    });
}
document.getElementById('tab-login-btn').addEventListener('click', () => {
    document.getElementById('tab-login').classList.add('active');
    document.getElementById('tab-register').classList.remove('active');
});
document.getElementById('tab-register-btn').addEventListener('click', () => {
    document.getElementById('tab-register').classList.add('active');
    document.getElementById('tab-login').classList.remove('active');
});
window.addEventListener('click', (event) => {
    if (event.target == modal) modal.style.display = 'none';
});

const btnPostar = document.getElementById('btn-postar');
if(btnPostar){
    btnPostar.addEventListener('click', () => {
        const texto = prompt('Digite o conteúdo para postar:');
        if(texto){
            fetch('/postar', {method:'POST', headers:{'Content-Type':'application/x-www-form-urlencoded'}, body:'conteudo='+encodeURIComponent(texto)}).then(()=>location.reload());
        }
    });
}

const btnFavoritos = document.getElementById('btn-favoritos');
btnFavoritos.addEventListener('click', () => {
    favoritosModal.style.display = 'block';
});

document.getElementById('fechar-favoritos').addEventListener('click', () => {
    favoritosModal.style.display = 'none';
});
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML, conteudos=conteudos, favoritos=favoritos)

@app.route('/login', methods=['POST'])
def login():
    usuario = request.form['usuario']
    senha = request.form['senha']
    if usuario in usuarios and usuarios[usuario] == senha:
        session['usuario_logado'] = usuario
        flash(f'Bem-vindo {usuario}!')
        if usuario not in favoritos:
            favoritos[usuario] = []
    else:
        flash('Usuário ou senha incorretos.')
    return redirect(url_for('index'))

@app.route('/register', methods=['POST'])
def register():
    usuario = request.form['usuario']
    senha = request.form['senha']
    senha2 = request.form['senha2']

    if senha != senha2:
        flash('As senhas não coincidem.')
    elif usuario in usuarios:
        flash('Usuário já existe.')
    else:
        usuarios[usuario] = senha
        favoritos[usuario] = []
        flash(f'Usuário {usuario} cadastrado com sucesso!')
    return redirect(url_for('index'))

@app.route('/admin-modificar', methods=['POST'])
def admin_modificar():
    if session.get('usuario_logado') != 'admin':
        flash('Somente o admin pode modificar.')
        return redirect(url_for('index'))

    novo_usuario = request.form['novo_usuario']
    nova_senha = request.form['nova_senha']

    usuarios.pop('admin')
    usuarios[novo_usuario] = nova_senha
    favoritos[novo_usuario] = favoritos.pop('admin', [])
    session['usuario_logado'] = novo_usuario
    flash('Login e senha do admin modificados com sucesso!')
    return redirect(url_for('index'))

@app.route('/postar', methods=['POST'])
def postar():
    if session.get('usuario_logado') != 'admin':
        flash('Somente o admin pode postar.')
        return redirect(url_for('index'))
    conteudo = request.form.get('conteudo')
    if conteudo:
        conteudos.append(conteudo)
        flash('Conteúdo postado!')
    return redirect(url_for('index'))

@app.route('/adicionar-favorito', methods=['POST'])
def adicionar_favorito():
    usuario = session.get('usuario_logado')
    if not usuario:
        flash('É necessário estar logado para adicionar favoritos.')
        return redirect(url_for('index'))
    post = request.form.get('post')
    if post and post not in favoritos.get(usuario, []):
        favoritos[usuario].append(post)
        flash('Post adicionado aos favoritos!')
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("Abra no navegador: http://127.0.0.1:5000")
    app.run(debug=True)