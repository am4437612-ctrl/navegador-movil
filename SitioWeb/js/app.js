/* Navegador Móvil · interacciones del sitio (sin dependencias externas) */
(function () {
  'use strict';

  var D = window.NAVEGADOR_DATOS;
  if (!D) {
    return;
  }

  var CLAVES = {
    tema: 'nm-tema',
    motor: 'nm-motor',
    fijadas: 'nm-fijadas',
    bloqueos: 'nm-bloqueos'
  };

  function leer(clave, porDefecto) {
    try {
      var valor = window.localStorage.getItem(clave);
      return valor === null ? porDefecto : valor;
    } catch (e) {
      return porDefecto;
    }
  }

  function guardar(clave, valor) {
    try {
      window.localStorage.setItem(clave, valor);
    } catch (e) {
      /* Almacenamiento no disponible (modo privado muy restrictivo): seguimos sin persistir. */
    }
  }

  function leerLista(clave, porDefecto) {
    try {
      var datos = JSON.parse(leer(clave, 'null'));
      return Array.isArray(datos) ? datos : porDefecto;
    } catch (e) {
      return porDefecto;
    }
  }

  function normalizar(texto) {
    return String(texto || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .trim();
  }

  function escapar(texto) {
    return String(texto)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function hostDe(url) {
    try {
      return new URL(url).hostname.replace(/^www\./i, '');
    } catch (e) {
      return url;
    }
  }

  function icono(nombre) {
    return '<svg class="icono" aria-hidden="true"><use href="#i-' + nombre + '"></use></svg>';
  }

  /* ============================== Tema y cabecera ============================== */

  var botonTema = document.getElementById('boton-tema');
  var metaTema = document.querySelector('meta[name="theme-color"]');

  function aplicarTema(tema) {
    var oscuro = tema === 'oscuro';
    document.documentElement.dataset.theme = oscuro ? 'oscuro' : 'claro';
    if (metaTema) {
      metaTema.setAttribute('content', oscuro ? '#0a0e18' : '#3566F0');
    }
    if (botonTema) {
      var etiqueta = oscuro ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro';
      botonTema.setAttribute('aria-label', etiqueta);
      botonTema.setAttribute('title', etiqueta);
    }
  }

  if (botonTema) {
    botonTema.addEventListener('click', function () {
      var nuevo = document.documentElement.dataset.theme === 'oscuro' ? 'claro' : 'oscuro';
      aplicarTema(nuevo);
      guardar(CLAVES.tema, nuevo);
    });
  }
  aplicarTema(document.documentElement.dataset.theme);

  var cabecera = document.getElementById('cabecera');
  function actualizarCabecera() {
    if (cabecera) {
      cabecera.classList.toggle('pegada', window.scrollY > 6);
    }
  }
  window.addEventListener('scroll', actualizarCabecera, { passive: true });
  actualizarCabecera();

  var botonMenu = document.getElementById('boton-menu');
  var nav = document.getElementById('nav-principal');
  if (botonMenu && nav) {
    var usarMenu = botonMenu.querySelector('use');
    var cerrarMenu = function () {
      nav.classList.remove('abierta');
      botonMenu.setAttribute('aria-expanded', 'false');
      botonMenu.setAttribute('aria-label', 'Abrir menú');
      if (usarMenu) {
        usarMenu.setAttribute('href', '#i-menu');
      }
    };
    var alternarMenu = function () {
      var abierto = nav.classList.toggle('abierta');
      botonMenu.setAttribute('aria-expanded', abierto ? 'true' : 'false');
      botonMenu.setAttribute('aria-label', abierto ? 'Cerrar menú' : 'Abrir menú');
      if (usarMenu) {
        usarMenu.setAttribute('href', abierto ? '#i-close' : '#i-menu');
      }
    };
    botonMenu.addEventListener('click', function (evento) {
      evento.stopPropagation();
      alternarMenu();
    });
    nav.addEventListener('click', function (evento) {
      if (evento.target.closest('a')) {
        cerrarMenu();
      }
    });
    document.addEventListener('click', function (evento) {
      if (nav.classList.contains('abierta') && !nav.contains(evento.target) && !botonMenu.contains(evento.target)) {
        cerrarMenu();
      }
    });
    document.addEventListener('keydown', function (evento) {
      if (evento.key === 'Escape') {
        cerrarMenu();
      }
    });
  }

  /* ================================= Buscador ================================= */

  var buscador = document.getElementById('buscador');
  var consulta = document.getElementById('consulta');
  var motor = document.getElementById('motor');
  var motores = {};
  D.searchEngines.forEach(function (item) {
    motores[item.id] = item;
  });

  if (motor) {
    motor.innerHTML = '';
    D.searchEngines.forEach(function (item) {
      var opcion = document.createElement('option');
      opcion.value = item.id;
      opcion.textContent = item.name;
      motor.appendChild(opcion);
    });
    var motorGuardado = leer(CLAVES.motor, D.defaultSearchEngine);
    motor.value = motores[motorGuardado] ? motorGuardado : D.defaultSearchEngine;
    motor.addEventListener('change', function () {
      guardar(CLAVES.motor, motor.value);
    });
  }

  function pareceDireccion(texto) {
    if (/\s/.test(texto)) {
      return false;
    }
    if (/^https?:\/\//i.test(texto)) {
      return true;
    }
    if (/^(localhost|(\d{1,3}\.){3}\d{1,3}|\[[0-9a-f:]+\])(:\d+)?(\/|$)/i.test(texto)) {
      return true;
    }
    return /^(www\.)?[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+(?::\d+)?(?:[/?#]|$)/i.test(texto);
  }

  function urlDeEntrada(texto) {
    if (/^https?:\/\//i.test(texto)) {
      return texto;
    }
    if (/^(localhost|(\d{1,3}\.){3}\d{1,3}|\[[0-9a-f:]+\])(:\d+)?(\/|$)/i.test(texto) ||
        /\.(local|internal)(?::\d+)?(\/|$)/i.test(texto)) {
      return 'http://' + texto;
    }
    return 'https://' + texto;
  }

  function abrirEnPestana(url) {
    var ventana = window.open(url, '_blank', 'noopener,noreferrer');
    if (ventana) {
      try {
        ventana.opener = null;
      } catch (e) {
        /* sin acceso a la ventana nueva: no es necesario */
      }
    }
  }

  if (buscador && consulta) {
    buscador.addEventListener('submit', function (evento) {
      evento.preventDefault();
      var texto = consulta.value.trim();
      if (!texto) {
        consulta.focus();
        return;
      }
      if (pareceDireccion(texto)) {
        var destino = urlDeEntrada(texto);
        try {
          var comprobada = new URL(destino);
          if (comprobada.protocol === 'http:' || comprobada.protocol === 'https:') {
            abrirEnPestana(comprobada.href);
            return;
          }
        } catch (e) {
          /* si no es una URL válida, se trata como búsqueda */
        }
      }
      var elegido = motores[motor ? motor.value : ''] || motores[D.defaultSearchEngine] || D.searchEngines[0];
      abrirEnPestana(elegido.template.replace('{q}', encodeURIComponent(texto)));
    });
  }

  /* ============================ Lanzador de apps ============================ */

  var apps = D.apps || [];
  var porUrl = {};
  apps.forEach(function (app) {
    porUrl[app.url] = app;
  });

  var appsRejilla = document.getElementById('apps-rejilla');
  var fijadasRejilla = document.getElementById('mis-apps-rejilla');
  var appsCategorias = document.getElementById('apps-categorias');
  var appsBuscar = document.getElementById('apps-buscar');
  var appsContador = document.getElementById('apps-contador');
  var misAppsCuenta = document.getElementById('mis-apps-cuenta');
  var misAppsVacio = document.getElementById('mis-apps-vacio');
  var appsVacio = document.getElementById('apps-vacio');
  var todasTitulo = document.getElementById('todas-titulo');

  var fijadasGuardadas = leerLista(CLAVES.fijadas, null);
  if (fijadasGuardadas === null) {
    fijadasGuardadas = apps.filter(function (app) { return app.default; }).map(function (app) { return app.url; });
  }
  var fijadas = [];
  fijadasGuardadas.forEach(function (url) {
    if (porUrl[url] && fijadas.indexOf(url) === -1) {
      fijadas.push(url);
    }
  });

  var categoriaActiva = 'Todas';
  var consultaApps = '';

  function esFijada(url) {
    return fijadas.indexOf(url) !== -1;
  }

  function esColorClaro(hex) {
    var limpio = String(hex || '').replace('#', '');
    if (limpio.length === 3) {
      limpio = limpio.split('').map(function (c) { return c + c; }).join('');
    }
    if (limpio.length !== 6) {
      return false;
    }
    var r = parseInt(limpio.slice(0, 2), 16);
    var g = parseInt(limpio.slice(2, 4), 16);
    var b = parseInt(limpio.slice(4, 6), 16);
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.64;
  }

  function alternarFijada(url) {
    var indice = fijadas.indexOf(url);
    if (indice === -1) {
      fijadas.push(url);
    } else {
      fijadas.splice(indice, 1);
    }
    guardar(CLAVES.fijadas, JSON.stringify(fijadas));
    pintarApps();
  }

  function tarjetaApp(app) {
    var fijada = esFijada(app.url);
    var tarjeta = document.createElement('article');
    tarjeta.className = 'app-card';
    tarjeta.dataset.url = app.url;

    var enlace = document.createElement('a');
    enlace.className = 'app-enlace';
    enlace.href = app.url;
    enlace.target = '_blank';
    enlace.rel = 'noopener noreferrer';
    enlace.title = 'Abrir ' + app.name + ' en una pestaña nueva';

    var iconoApp = document.createElement('span');
    iconoApp.className = 'app-icono' + (esColorClaro(app.color) ? ' oscuro' : '');
    iconoApp.style.setProperty('--color-app', app.color);
    iconoApp.setAttribute('aria-hidden', 'true');
    iconoApp.textContent = app.glyph;

    var info = document.createElement('span');
    info.className = 'app-info';
    var nombre = document.createElement('strong');
    nombre.textContent = app.name;
    var detalle = document.createElement('small');
    detalle.textContent = app.category + ' · ' + hostDe(app.url);
    info.appendChild(nombre);
    info.appendChild(detalle);

    enlace.appendChild(iconoApp);
    enlace.appendChild(info);

    var boton = document.createElement('button');
    boton.type = 'button';
    boton.className = 'app-estrella' + (fijada ? ' activa' : '');
    boton.setAttribute('aria-pressed', fijada ? 'true' : 'false');
    boton.setAttribute('aria-label', (fijada ? 'Quitar ' : 'Añadir ') + app.name + (fijada ? ' de Mis apps' : ' a Mis apps'));
    boton.title = fijada ? 'Quitar de Mis apps' : 'Añadir a Mis apps';
    boton.innerHTML = icono('star');
    boton.addEventListener('click', function () {
      alternarFijada(app.url);
    });

    tarjeta.appendChild(enlace);
    tarjeta.appendChild(boton);
    return tarjeta;
  }

  function visibles() {
    var buscado = normalizar(consultaApps);
    return apps.filter(function (app) {
      if (categoriaActiva !== 'Todas' && app.category !== categoriaActiva) {
        return false;
      }
      if (!buscado) {
        return true;
      }
      var pajar = normalizar([app.name, app.category, hostDe(app.url), app.url].join(' '));
      return pajar.indexOf(buscado) !== -1;
    });
  }

  function pintarCategorias() {
    if (!appsCategorias) {
      return;
    }
    appsCategorias.innerHTML = '';
    ['Todas'].concat(D.categories).forEach(function (categoria) {
      var boton = document.createElement('button');
      boton.type = 'button';
      boton.className = 'categoria' + (categoria === categoriaActiva ? ' activa' : '');
      boton.textContent = categoria;
      boton.dataset.categoria = categoria;
      boton.setAttribute('aria-pressed', categoria === categoriaActiva ? 'true' : 'false');
      boton.addEventListener('click', function () {
        categoriaActiva = categoria;
        pintarCategorias();
        pintarApps();
      });
      appsCategorias.appendChild(boton);
    });
  }

  function pintarApps() {
    if (!appsRejilla) {
      return;
    }
    // Mis apps: siempre las favoritas, en el orden del catálogo.
    if (fijadasRejilla) {
      fijadasRejilla.innerHTML = '';
      var fijas = apps.filter(function (app) { return esFijada(app.url); });
      fijas.forEach(function (app) {
        fijadasRejilla.appendChild(tarjetaApp(app));
      });
      if (misAppsCuenta) {
        misAppsCuenta.textContent = String(fijas.length);
      }
      if (misAppsVacio) {
        misAppsVacio.hidden = fijas.length !== 0;
      }
    }

    var lista = visibles();
    appsRejilla.innerHTML = '';
    lista.forEach(function (app) {
      appsRejilla.appendChild(tarjetaApp(app));
    });
    if (appsVacio) {
      appsVacio.hidden = lista.length !== 0;
    }
    if (appsContador) {
      appsContador.textContent = lista.length === apps.length
        ? apps.length + ' apps en ' + D.categories.length + ' categorías'
        : 'Mostrando ' + lista.length + ' de ' + apps.length + ' apps';
    }
    if (todasTitulo) {
      if (normalizar(consultaApps)) {
        todasTitulo.textContent = 'Resultados para «' + consultaApps.trim() + '»';
      } else if (categoriaActiva !== 'Todas') {
        todasTitulo.textContent = categoriaActiva;
      } else {
        todasTitulo.textContent = 'Todas las apps';
      }
    }
  }

  if (appsBuscar) {
    appsBuscar.addEventListener('input', function () {
      consultaApps = appsBuscar.value;
      pintarApps();
    });
  }
  pintarCategorias();
  pintarApps();

  /* =========================== Comprobador de dominios =========================== */

  var trackerDomains = D.trackerDomains || [];
  var formComprobar = document.getElementById('form-comprobar');
  var entradaDominio = document.getElementById('dominio');
  var resultado = document.getElementById('resultado');
  var bloqueosLista = document.getElementById('bloqueos-lista');
  var bloqueosVacio = document.getElementById('bloqueos-vacio');
  var vaciarBloqueos = document.getElementById('vaciar-bloqueos');

  var bloqueos = leerLista(CLAVES.bloqueos, []).filter(function (valor) {
    return typeof valor === 'string' && valor.length > 0;
  });
  var ultimoHost = '';

  function extraerHost(texto) {
    var valor = String(texto || '').trim().toLowerCase();
    if (!valor) {
      return null;
    }
    if (valor.indexOf('://') !== -1) {
      try {
        valor = new URL(valor).hostname;
      } catch (e) {
        return null;
      }
    } else if (valor.indexOf('//') === 0) {
      try {
        valor = new URL('https:' + valor).hostname;
      } catch (e) {
        return null;
      }
    } else {
      valor = valor.split('/')[0].split('?')[0].split('#')[0];
      if (valor.indexOf('@') !== -1) {
        valor = valor.split('@').pop();
      }
      if (valor.charAt(0) === '[') {
        return null;
      }
      var ultimoDosPuntos = valor.lastIndexOf(':');
      if (ultimoDosPuntos !== -1 && valor.indexOf(':') === ultimoDosPuntos) {
        valor = valor.slice(0, ultimoDosPuntos);
      }
    }
    valor = valor.replace(/^\.+|\.+$/g, '');
    if (valor.indexOf('www.') === 0) {
      valor = valor.slice(4);
    }
    var patron = /^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})$/;
    return patron.test(valor) ? valor : null;
  }

  function coincide(host, dominio) {
    return host === dominio || host.slice(-(dominio.length + 1)) === '.' + dominio;
  }

  function dominioQueCoincide(host, lista) {
    for (var i = 0; i < lista.length; i += 1) {
      if (coincide(host, lista[i])) {
        return lista[i];
      }
    }
    return null;
  }

  function guardarBloqueos() {
    guardar(CLAVES.bloqueos, JSON.stringify(bloqueos));
  }

  function pintarBloqueos() {
    if (!bloqueosLista) {
      return;
    }
    bloqueosLista.innerHTML = '';
    bloqueos.forEach(function (dominio) {
      var chip = document.createElement('span');
      chip.className = 'chip-bloqueo';
      var texto = document.createElement('span');
      texto.textContent = dominio;
      var quitar = document.createElement('button');
      quitar.type = 'button';
      quitar.setAttribute('aria-label', 'Quitar ' + dominio + ' de tu lista');
      quitar.title = 'Quitar de mi lista';
      quitar.textContent = '×';
      quitar.addEventListener('click', function () {
        bloqueos = bloqueos.filter(function (valor) { return valor !== dominio; });
        guardarBloqueos();
        pintarBloqueos();
        if (ultimoHost) {
          mostrarComprobacion(ultimoHost);
        }
      });
      chip.appendChild(texto);
      chip.appendChild(quitar);
      bloqueosLista.appendChild(chip);
    });
    if (bloqueosVacio) {
      bloqueosVacio.hidden = bloqueos.length !== 0;
    }
    if (vaciarBloqueos) {
      vaciarBloqueos.hidden = bloqueos.length === 0;
    }
  }

  function mostrarResultado(tipo, iconoNombre, titulo, texto, accionesHtml) {
    if (!resultado) {
      return;
    }
    resultado.hidden = false;
    resultado.className = 'resultado ' + tipo;
    resultado.innerHTML =
      '<span class="resultado-icono">' + icono(iconoNombre) + '</span>' +
      '<div><strong>' + escapar(titulo) + '</strong><p>' + texto + '</p>' +
      (accionesHtml ? '<div class="acciones">' + accionesHtml + '</div>' : '') +
      '</div>';
  }

  function mostrarComprobacion(host) {
    if (!host) {
      return;
    }
    ultimoHost = host;
    var integrado = dominioQueCoincide(host, trackerDomains);
    var propio = dominioQueCoincide(host, bloqueos);
    var hostSeguro = '<code>' + escapar(host) + '</code>';

    if (integrado) {
      mostrarResultado(
        'bloqueado',
        'shield',
        'Bloqueado por la lista integrada',
        hostSeguro + ' coincide con <code>' + escapar(integrado) + '</code>, incluido en los ' +
          trackerDomains.length + ' dominios de anuncios, analítica y rastreo del navegador. También se bloquearían sus subdominios.'
      );
      return;
    }
    if (propio) {
      mostrarResultado(
        'bloqueado',
        'shield',
        'Bloqueado por tu lista personalizada',
        hostSeguro + ' coincide con <code>' + escapar(propio) + '</code>, que has añadido en este navegador.',
        '<button type="button" class="btn btn-secundario" data-accion="quitar">Quitar de mi lista</button>'
      );
      return;
    }
    mostrarResultado(
      'libre',
      'globe',
      'No está en las listas',
      hostSeguro + ' no aparece entre los ' + trackerDomains.length +
        ' dominios integrados ni en tu lista personalizada. Eso no significa que el sitio sea seguro: solo que no está en estas listas.',
      '<button type="button" class="btn btn-secundario" data-accion="anadir">Añadir a mi lista</button>'
    );
  }

  function comprobarValor(texto) {
    ultimoHost = '';
    var host = extraerHost(texto);
    if (!host) {
      mostrarResultado(
        'error',
        'close',
        'Dominio no válido',
        'Escribe un dominio como <code>ejemplo.com</code> o <code>sub.ejemplo.com</code>. No hace falta incluir <code>https://</code>.'
      );
      return;
    }
    mostrarComprobacion(host);
  }

  if (resultado) {
    resultado.addEventListener('click', function (evento) {
      var boton = evento.target.closest('[data-accion]');
      if (!boton || !ultimoHost) {
        return;
      }
      var accion = boton.dataset.accion;
      if (accion === 'anadir') {
        if (bloqueos.indexOf(ultimoHost) === -1) {
          bloqueos.push(ultimoHost);
          guardarBloqueos();
          pintarBloqueos();
        }
        mostrarComprobacion(ultimoHost);
      } else if (accion === 'quitar') {
        bloqueos = bloqueos.filter(function (valor) {
          return !coincide(ultimoHost, valor) && !coincide(valor, ultimoHost);
        });
        guardarBloqueos();
        pintarBloqueos();
        mostrarComprobacion(ultimoHost);
      }
    });
  }

  if (formComprobar && entradaDominio) {
    formComprobar.addEventListener('submit', function (evento) {
      evento.preventDefault();
      comprobarValor(entradaDominio.value);
    });
  }

  if (vaciarBloqueos) {
    vaciarBloqueos.addEventListener('click', function () {
      bloqueos = [];
      guardarBloqueos();
      pintarBloqueos();
      if (ultimoHost) {
        mostrarComprobacion(ultimoHost);
      }
    });
  }

  pintarBloqueos();

  /* ==================== Contador de descargas y notificador ==================== */

  var REPO_GH = 'am4437612-ctrl/navegador-movil';
  var API_RELEASES = 'https://api.github.com/repos/' + REPO_GH + '/releases?per_page=100';
  var CLAVE_DESCARGAS = 'nm-descargas';
  var CLAVE_AVISOS = 'nm-avisos';
  var CLAVE_AVISO_VISTO = 'nm-aviso-version';
  var MINUTOS_CACHE_DESCARGAS = 10;

  var elTotal = document.getElementById('descargas-total');
  var elPc = document.getElementById('descargas-pc');
  var elIphone = document.getElementById('descargas-iphone');
  var elUltima = document.getElementById('version-ultima');
  var elResumen = document.getElementById('descargas-resumen');
  var avisoVersion = document.getElementById('aviso-version');
  var avisoTexto = document.getElementById('aviso-version-texto');
  var avisoEnlace = document.getElementById('aviso-version-enlace');
  var cerrarAviso = document.getElementById('cerrar-aviso-version');
  var notiEstado = document.getElementById('notificador-estado');
  var botonAvisos = document.getElementById('boton-avisos');
  var botonComprobar = document.getElementById('boton-comprobar');
  var notiNota = document.getElementById('notificador-nota');
  var ultimaVersion = null;
  var cargandoDescargas = false;

  function numero(valor) {
    try {
      return Number(valor).toLocaleString('es-ES');
    } catch (e) {
      return String(valor);
    }
  }

  function limpiarVersion(tag) {
    return String(tag || '').replace(/^v/i, '').trim();
  }

  function compararVersiones(a, b) {
    var pa = limpiarVersion(a).split(/[.+-]/);
    var pb = limpiarVersion(b).split(/[.+-]/);
    var n = Math.max(pa.length, pb.length);
    for (var i = 0; i < n; i++) {
      var na = parseInt(pa[i], 10) || 0;
      var nb = parseInt(pb[i], 10) || 0;
      if (na !== nb) {
        return na > nb ? 1 : -1;
      }
    }
    return 0;
  }

  function esVersionNueva(tag) {
    return compararVersiones(tag, D.versionPc) > 0;
  }

  function reducirReleases(releases) {
    return (releases || []).map(function (r) {
      return {
        tag_name: r.tag_name,
        html_url: r.html_url,
        draft: !!r.draft,
        prerelease: !!r.prerelease,
        published_at: r.published_at || '',
        body: String(r.body || '').slice(0, 2000),
        assets: (r.assets || []).map(function (a) {
          return { name: a.name, download_count: Number(a.download_count) || 0 };
        })
      };
    });
  }

  function leerCacheDescargas() {
    try {
      var datos = JSON.parse(leer(CLAVE_DESCARGAS, 'null'));
      if (datos && Array.isArray(datos.releases) && datos.ts) {
        return datos;
      }
    } catch (e) {
      /* caché corrupta: se ignora */
    }
    return null;
  }

  function resumirReleases(releases) {
    var publicadas = (releases || []).filter(function (r) { return r && !r.draft; });
    publicadas.sort(function (a, b) { return compararVersiones(b.tag_name, a.tag_name); });
    var ultima = publicadas[0] || null;
    var pc = 0;
    var iphone = 0;
    publicadas.forEach(function (r) {
      (r.assets || []).forEach(function (asset) {
        var nombre = String(asset.name || '');
        var descargas = Number(asset.download_count) || 0;
        if (/^NavegadorMovil-PC-/i.test(nombre)) {
          pc += descargas;
        } else if (/^NavegadorMovil-iPhone-/i.test(nombre)) {
          iphone += descargas;
        }
      });
    });
    return { total: pc + iphone, pc: pc, iphone: iphone, ultima: ultima };
  }

  function horaActual() {
    try {
      return new Date().toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' });
    } catch (e) {
      return 'ahora';
    }
  }

  function pintarContador(resumen) {
    if (!resumen) {
      return;
    }
    if (elTotal) {
      elTotal.textContent = numero(resumen.total);
    }
    if (elPc) {
      elPc.textContent = numero(resumen.pc);
    }
    if (elIphone) {
      elIphone.textContent = numero(resumen.iphone);
    }
    if (resumen.ultima) {
      if (elUltima) {
        elUltima.textContent = limpiarVersion(resumen.ultima.tag_name);
      }
      if (elResumen) {
        elResumen.textContent = 'Descargas de GitHub Releases (PC + iPhone), actualizado ' + horaActual() + '.';
      }
    }
  }

  function pintarEstadoNotificador(resumen, esError) {
    if (!notiEstado) {
      return;
    }
    if (esError) {
      notiEstado.dataset.estado = 'error';
      notiEstado.textContent = resumen && resumen.ultima
        ? 'No se pudo consultar GitHub ahora. Último dato: versión ' + limpiarVersion(resumen.ultima.tag_name) + '.'
        : 'No se pudo consultar GitHub. Se reintentará al recargar la página.';
      return;
    }
    if (!resumen || !resumen.ultima) {
      notiEstado.dataset.estado = '';
      notiEstado.textContent = 'Aún no hay versiones publicadas en GitHub.';
      return;
    }
    var version = limpiarVersion(resumen.ultima.tag_name);
    if (esVersionNueva(resumen.ultima.tag_name)) {
      notiEstado.dataset.estado = 'nueva';
      notiEstado.textContent = 'Nueva versión disponible: ' + version + ' (tienes la ' + D.versionPc + ').';
    } else {
      notiEstado.dataset.estado = 'ok';
      notiEstado.textContent = 'Estás al día: última versión ' + version + '.';
    }
  }

  function avisosActivados() {
    return leer(CLAVE_AVISOS, '0') === '1';
  }

  function pintarBotonAvisos() {
    if (!botonAvisos) {
      return;
    }
    if (!('Notification' in window)) {
      botonAvisos.disabled = true;
      botonAvisos.textContent = 'Notificaciones no disponibles';
      botonAvisos.setAttribute('aria-pressed', 'false');
      if (notiNota) {
        notiNota.textContent = 'Tu navegador no admite notificaciones; el aviso de nueva versión seguirá apareciendo arriba en esta web.';
      }
      return;
    }
    var activo = avisosActivados() && Notification.permission === 'granted';
    botonAvisos.setAttribute('aria-pressed', activo ? 'true' : 'false');
    botonAvisos.textContent = activo ? 'Avisos activados ✓ (pulsa para desactivar)' : 'Activar avisos del navegador';
  }

  function fechaLegible(iso) {
    if (!iso) {
      return '';
    }
    try {
      return new Date(iso).toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric' });
    } catch (e) {
      return '';
    }
  }

  function pintarVersionDinamica(ultima) {
    var lista = document.getElementById('lista-versiones');
    if (!lista) {
      return;
    }
    var existente = document.getElementById('version-dinamica');
    if (!ultima || !esVersionNueva(ultima.tag_name)) {
      if (existente) {
        existente.parentNode.removeChild(existente);
      }
      return;
    }
    var version = limpiarVersion(ultima.tag_name);
    var tag = String(ultima.tag_name || '');
    var cuerpo = String(ultima.body || '');
    var art = existente;
    if (!art) {
      art = document.createElement('article');
      art.id = 'version-dinamica';
      art.className = 'version-item version-nueva';
      lista.insertBefore(art, lista.firstChild);
    }
    if (art.dataset.tag === tag && art.dataset.body === cuerpo) {
      return;
    }
    art.dataset.tag = tag;
    art.dataset.body = cuerpo;
    while (art.firstChild) {
      art.removeChild(art.firstChild);
    }

    var cabecera = document.createElement('div');
    cabecera.className = 'version-cabecera';
    var titulo = document.createElement('h3');
    titulo.textContent = 'Navegador Móvil ' + version;
    cabecera.appendChild(titulo);
    var fecha = fechaLegible(ultima.published_at);
    if (fecha) {
      var spanFecha = document.createElement('span');
      spanFecha.className = 'version-fecha';
      spanFecha.textContent = fecha;
      cabecera.appendChild(spanFecha);
    }
    var etiqueta = document.createElement('span');
    etiqueta.className = 'version-etiqueta';
    etiqueta.textContent = 'Nueva · publicada en GitHub';
    cabecera.appendChild(etiqueta);
    art.appendChild(cabecera);

    var lineas = cuerpo.split(/\r?\n/).map(function (linea) {
      return linea.replace(/^[\s#>*\-–—•]+/, '').replace(/[*_`]/g, '').trim();
    }).filter(function (linea) {
      return linea.length > 0;
    });
    if (lineas.length) {
      var ul = document.createElement('ul');
      lineas.slice(0, 8).forEach(function (linea) {
        var li = document.createElement('li');
        li.textContent = linea;
        ul.appendChild(li);
      });
      art.appendChild(ul);
    } else {
      var aviso = document.createElement('p');
      aviso.className = 'novedades-mas';
      aviso.textContent = 'Hay una versión nueva publicada en GitHub.';
      art.appendChild(aviso);
    }
    var pie = document.createElement('p');
    pie.className = 'novedades-mas version-dinamica-enlace';
    var enlace = document.createElement('a');
    enlace.href = ultima.html_url || ('https://github.com/' + REPO_GH + '/releases');
    enlace.target = '_blank';
    enlace.rel = 'noopener';
    enlace.textContent = 'Ver notas completas y descargas de la versión ' + version + ' en GitHub';
    pie.appendChild(enlace);
    art.appendChild(pie);
  }

  function mostrarAvisoVersion(ultima) {
    if (!avisoVersion || !ultima) {
      return;
    }
    var version = limpiarVersion(ultima.tag_name);
    if (!esVersionNueva(ultima.tag_name)) {
      avisoVersion.hidden = true;
      return;
    }
    if (leer(CLAVE_AVISO_VISTO, '') === String(ultima.tag_name)) {
      avisoVersion.hidden = true;
      return;
    }
    if (avisoTexto) {
      avisoTexto.textContent = 'Navegador Móvil ' + version + ' ya está disponible (tienes la ' + D.versionPc + ').';
    }
    if (avisoEnlace) {
      avisoEnlace.href = ultima.html_url || ('https://github.com/' + REPO_GH + '/releases');
    }
    avisoVersion.hidden = false;
    if ('Notification' in window && Notification.permission === 'granted' && avisosActivados()) {
      var claveNoti = 'nm-aviso-notificado-' + String(ultima.tag_name);
      if (leer(claveNoti, '0') !== '1') {
        try {
          var n = new Notification('Nueva versión de Navegador Móvil', {
            body: 'Ya está disponible la versión ' + version + '. Pulsa para ver las novedades.',
            icon: 'assets/icono-192.png',
            tag: 'nm-version-' + version
          });
          n.onclick = function () {
            window.focus();
            window.open(ultima.html_url || ('https://github.com/' + REPO_GH + '/releases'), '_blank', 'noopener');
            n.close();
          };
          guardar(claveNoti, '1');
        } catch (e) {
          /* El navegador no permite mostrar la notificación aunque el permiso figure como concedido. */
        }
      }
    }
  }

  function procesarDescargas(releases, esError) {
    var resumen = null;
    if (!esError && Array.isArray(releases)) {
      resumen = resumirReleases(releases);
      pintarContador(resumen);
      pintarEstadoNotificador(resumen, false);
      pintarVersionDinamica(resumen.ultima);
      if (resumen.ultima) {
        ultimaVersion = String(resumen.ultima.tag_name);
        mostrarAvisoVersion(resumen.ultima);
      }
    } else {
      var cache = leerCacheDescargas();
      resumen = cache ? resumirReleases(cache.releases) : null;
      if (resumen && resumen.ultima) {
        ultimaVersion = String(resumen.ultima.tag_name);
        pintarContador(resumen);
        pintarEstadoNotificador(resumen, true);
        pintarVersionDinamica(resumen.ultima);
      } else {
        pintarEstadoNotificador(null, true);
      }
    }
    return resumen;
  }

  function cargarDescargas(forzar) {
    if (cargandoDescargas) {
      return;
    }
    var cache = leerCacheDescargas();
    var ahora = Date.now();
    if (!forzar && cache && (ahora - Number(cache.ts)) < MINUTOS_CACHE_DESCARGAS * 60000) {
      procesarDescargas(cache.releases, false);
      return;
    }
    if (cache) {
      procesarDescargas(cache.releases, false);
    }
    if (typeof window.fetch !== 'function') {
      procesarDescargas(null, true);
      return;
    }
    cargandoDescargas = true;
    if (botonComprobar) {
      botonComprobar.disabled = true;
    }
    window.fetch(API_RELEASES, { headers: { Accept: 'application/vnd.github+json' }, cache: 'no-store' })
      .then(function (respuesta) {
        if (!respuesta.ok) {
          throw new Error('HTTP ' + respuesta.status);
        }
        return respuesta.json();
      })
      .then(function (releases) {
        if (!Array.isArray(releases)) {
          throw new Error('Respuesta inesperada');
        }
        var reducidas = reducirReleases(releases);
        guardar(CLAVE_DESCARGAS, JSON.stringify({ ts: Date.now(), releases: reducidas }));
        procesarDescargas(reducidas, false);
      })
      .catch(function () {
        procesarDescargas(null, true);
      })
      .then(function () {
        cargandoDescargas = false;
        if (botonComprobar) {
          botonComprobar.disabled = false;
          botonComprobar.textContent = 'Comprobar ahora';
        }
      });
  }

  if (avisoVersion) {
    avisoVersion.hidden = true;
  }
  if (cerrarAviso) {
    cerrarAviso.addEventListener('click', function () {
      if (avisoVersion) {
        avisoVersion.hidden = true;
      }
      if (ultimaVersion) {
        guardar(CLAVE_AVISO_VISTO, String(ultimaVersion));
      }
    });
  }
  if (botonAvisos) {
    pintarBotonAvisos();
    botonAvisos.addEventListener('click', function () {
      if (!('Notification' in window)) {
        return;
      }
      if (avisosActivados() && Notification.permission === 'granted') {
        guardar(CLAVE_AVISOS, '0');
        pintarBotonAvisos();
        if (notiNota) {
          notiNota.textContent = 'Avisos del navegador desactivados. El aviso de nueva versión seguirá apareciendo arriba en esta web.';
        }
        return;
      }
      if (Notification.permission === 'denied') {
        if (notiNota) {
          notiNota.textContent = 'Has bloqueado las notificaciones en este navegador. Puedes volver a permitirlas en los ajustes del sitio; mientras tanto, el aviso seguirá apareciendo arriba en esta web.';
        }
        pintarBotonAvisos();
        return;
      }
      var pedir = Notification.permission === 'granted'
        ? Promise.resolve('granted')
        : Notification.requestPermission();
      Promise.resolve(pedir).then(function (permiso) {
        if (permiso === 'granted') {
          guardar(CLAVE_AVISOS, '1');
          if (notiNota) {
            notiNota.textContent = 'Avisos activados: te avisaremos aquí y con una notificación del navegador cuando haya una versión nueva.';
          }
          pintarBotonAvisos();
          if (ultimaVersion) {
            mostrarAvisoVersion({ tag_name: ultimaVersion, html_url: (avisoEnlace && avisoEnlace.href) || '' });
          }
        } else {
          guardar(CLAVE_AVISOS, '0');
          pintarBotonAvisos();
          if (notiNota) {
            notiNota.textContent = 'No se concedió permiso para notificaciones. El aviso de nueva versión seguirá apareciendo arriba en esta web.';
          }
        }
      });
    });
  }
  if (botonComprobar) {
    botonComprobar.addEventListener('click', function () {
      if (botonComprobar.disabled) {
        return;
      }
      botonComprobar.disabled = true;
      botonComprobar.textContent = 'Comprobando…';
      cargarDescargas(true);
    });
  }

  window.NavegadorNovedades = {
    compararVersiones: compararVersiones,
    resumirReleases: resumirReleases,
    procesarDescargas: procesarDescargas,
    cargarDescargas: cargarDescargas,
    api: API_RELEASES
  };

  cargarDescargas(false);

  /* ============================== Service worker ============================== */

  if ('serviceWorker' in navigator && /^https?:$/.test(window.location.protocol)) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('sw.js').catch(function () { /* sin soporte o sin HTTPS */ });
    });
  }
})();
