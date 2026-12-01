/**
 * ManualIA · Web App de Google Apps Script
 *
 * Recibe un SOP en JSON desde el backend (FastAPI) y:
 *   1. Crea (o actualiza) un Google Doc con formato.
 *   2. Lo guarda en la carpeta de Drive "Manuales – Valle Verde".
 *   3. Lo comparte (solo lectura) con el equipo y le envía un correo con el enlace.
 *   4. Devuelve { ok: true, url, id }.
 *
 * Con { accion: "correo", para, asunto, html } solo envía ese correo (verificación de cuenta y
 * recuperación de contraseña cuando el backend corre donde el SMTP está bloqueado, como Render).
 *
 * Configuración en "Configuración del proyecto" → "Propiedades del script" (NUNCA en el código):
 *   SECRETO        (obligatorio) el mismo valor que APPS_SCRIPT_SECRETO en el .env del backend
 *   DESTINATARIOS  (obligatorio) correos del equipo separados por coma
 *   NOMBRE_CARPETA (opcional)    por defecto "Manuales – Valle Verde"
 *   CARPETA_ID     (automático)  lo guarda el script la primera vez que crea la carpeta
 *
 * Nota: una Web App no puede leer encabezados HTTP, por eso el secreto viaja en el cuerpo JSON.
 */

const NOMBRE_CARPETA_POR_DEFECTO = 'Manuales – Valle Verde';
const COLOR_PRIMARIO = '#4F46E5';
const COLOR_AVISO = '#FFFBEB';
const COLOR_FICHA = '#F1F5F9';

// ---------------------------------------------------------------------------
// Puntos de entrada
// ---------------------------------------------------------------------------

/** Permite comprobar desde el navegador que la URL de la Web App funciona. */
function doGet() {
  return responder({ ok: true, servicio: 'ManualIA', mensaje: 'La Web App está activa. Usa POST.' });
}

function doPost(e) {
  try {
    const datos = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    const props = PropertiesService.getScriptProperties();

    if (!secretoValido(datos.secreto, props.getProperty('SECRETO'))) {
      return responder({ ok: false, error: 'No autorizado' });
    }
    if (datos.accion === 'correo') {
      enviarCorreoDeCuenta(datos);
      return responder({ ok: true });
    }
    validarSop(datos.sop);

    const destinatarios = leerDestinatarios(props);
    const esActualizacion = Boolean(datos.doc_id);
    const doc = esActualizacion ? abrirDocumento(datos.doc_id) : DocumentApp.create('SOP – ' + datos.sop.titulo);

    doc.setName('SOP – ' + datos.sop.titulo);
    escribirDocumento(doc.getBody(), datos.sop);
    doc.saveAndClose();

    const archivo = DriveApp.getFileById(doc.getId());
    if (!esActualizacion) archivo.moveTo(obtenerCarpeta(props));
    compartirConEquipo(archivo, destinatarios);

    const url = doc.getUrl();
    enviarCorreo(destinatarios, datos.sop, url, esActualizacion);
    return responder({ ok: true, url: url, id: doc.getId() });
  } catch (error) {
    console.error(error); // visible en "Ejecuciones" del editor de Apps Script
    return responder({ ok: false, error: String(error && error.message ? error.message : error) });
  }
}

/**
 * Ejecútala UNA vez desde el editor (botón ▶ Ejecutar) para conceder los permisos
 * y crear la carpeta. No crea documentos ni envía correos.
 */
function autorizar() {
  const props = PropertiesService.getScriptProperties();
  const carpeta = obtenerCarpeta(props);
  console.log('Carpeta lista: ' + carpeta.getName() + ' (' + carpeta.getUrl() + ')');
  console.log('Correos que aún puedes enviar hoy: ' + MailApp.getRemainingDailyQuota());
  console.log('Destinatarios configurados: ' + leerDestinatarios(props).join(', '));
  console.log('Secreto configurado: ' + (props.getProperty('SECRETO') ? 'sí' : 'NO'));
}

// ---------------------------------------------------------------------------
// Seguridad y validación
// ---------------------------------------------------------------------------

/** Compara sin cortar en el primer carácter distinto (evita ataques por tiempo). */
function secretoValido(recibido, esperado) {
  if (!esperado || typeof recibido !== 'string' || recibido.length !== esperado.length) return false;
  let diferencia = 0;
  for (let i = 0; i < esperado.length; i++) {
    diferencia |= recibido.charCodeAt(i) ^ esperado.charCodeAt(i);
  }
  return diferencia === 0;
}

function validarSop(sop) {
  if (!sop || typeof sop.titulo !== 'string' || !sop.titulo.trim()) {
    throw new Error('El SOP no tiene título');
  }
  if (!Array.isArray(sop.pasos) || sop.pasos.length === 0) {
    throw new Error('El SOP no tiene pasos');
  }
}

function leerDestinatarios(props) {
  const lista = (props.getProperty('DESTINATARIOS') || '')
    .split(',')
    .map(function (c) { return c.trim(); })
    .filter(function (c) { return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(c); });
  if (lista.length === 0) throw new Error('Falta la propiedad DESTINATARIOS (correos separados por coma)');
  return lista;
}

// ---------------------------------------------------------------------------
// Drive
// ---------------------------------------------------------------------------

function abrirDocumento(docId) {
  try {
    return DocumentApp.openById(docId);
  } catch (error) {
    throw new Error('No se encontró el documento anterior (' + docId + '). ¿Lo borraron de Drive?');
  }
}

function obtenerCarpeta(props) {
  const id = props.getProperty('CARPETA_ID');
  if (id) {
    try {
      return DriveApp.getFolderById(id);
    } catch (error) {
      // la carpeta se borró: se crea otra
    }
  }
  const nombre = props.getProperty('NOMBRE_CARPETA') || NOMBRE_CARPETA_POR_DEFECTO;
  const existentes = DriveApp.getFoldersByName(nombre);
  const carpeta = existentes.hasNext() ? existentes.next() : DriveApp.createFolder(nombre);
  props.setProperty('CARPETA_ID', carpeta.getId());
  return carpeta;
}

/** Solo lectura y solo para el equipo: nada de "cualquiera con el enlace". */
function compartirConEquipo(archivo, destinatarios) {
  const yo = Session.getEffectiveUser().getEmail();
  destinatarios
    .filter(function (c) { return c.toLowerCase() !== yo.toLowerCase(); })
    .forEach(function (correo) {
      try {
        archivo.addViewer(correo);
      } catch (error) {
        console.warn('No se pudo compartir con ' + correo + ': ' + error);
      }
    });
}

// ---------------------------------------------------------------------------
// Documento
// ---------------------------------------------------------------------------

function escribirDocumento(cuerpo, sop) {
  cuerpo.clear();
  cuerpo.setMarginTop(54).setMarginBottom(54).setMarginLeft(60).setMarginRight(60);

  const titulo = cuerpo.appendParagraph(sop.titulo).setHeading(DocumentApp.ParagraphHeading.TITLE);
  titulo.editAsText().setForegroundColor(COLOR_PRIMARIO);

  cuerpo.appendParagraph(sop.objetivo || '').editAsText().setItalic(true).setFontSize(12);

  // Ficha
  const tiempo = sop.tiempo_estimado_min === null || sop.tiempo_estimado_min === undefined
    ? '(por confirmar)'
    : sop.tiempo_estimado_min + ' min';
  const ficha = cuerpo.appendTable([
    ['Área', sop.area || '(por confirmar)'],
    ['Alcance', sop.alcance || '(por confirmar)'],
    ['Tiempo estimado', tiempo],
  ]);
  estilizarTablaClaveValor(ficha);

  // Responsables (tabla)
  if (sop.responsables && sop.responsables.length) {
    seccion(cuerpo, 'Responsables');
    const filas = [['Rol']].concat(sop.responsables.map(function (r) { return [r]; }));
    const tabla = cuerpo.appendTable(filas);
    estilizarCabecera(tabla.getRow(0));
  }

  // Requisitos previos
  if (sop.requisitos_previos && sop.requisitos_previos.length) {
    seccion(cuerpo, 'Antes de empezar');
    sop.requisitos_previos.forEach(function (r) {
      cuerpo.appendListItem(r).setGlyphType(DocumentApp.GlyphType.BULLET);
    });
  }

  // Pasos numerados: acción en negrita, luego detalle y responsable
  seccion(cuerpo, 'Pasos');
  sop.pasos.forEach(function (paso) {
    const accion = String(paso.accion || '').trim();
    let texto = accion;
    if (paso.detalle) texto += ': ' + paso.detalle;
    if (paso.responsable) texto += ' (Responsable: ' + paso.responsable + ')';
    const item = cuerpo.appendListItem(texto).setGlyphType(DocumentApp.GlyphType.NUMBER);
    if (accion) item.editAsText().setBold(0, accion.length - 1, true);
  });

  // Advertencias resaltadas
  if (sop.advertencias && sop.advertencias.length) {
    seccion(cuerpo, 'Advertencias');
    const tabla = cuerpo.appendTable(sop.advertencias.map(function (a) { return ['⚠ ' + a]; }));
    for (let i = 0; i < tabla.getNumRows(); i++) {
      tabla.getRow(i).getCell(0).setBackgroundColor(COLOR_AVISO);
    }
    tabla.setBorderColor('#FCD34D');
  }

  // Preguntas frecuentes
  if (sop.preguntas_frecuentes && sop.preguntas_frecuentes.length) {
    seccion(cuerpo, 'Preguntas frecuentes');
    sop.preguntas_frecuentes.forEach(function (faq) {
      cuerpo.appendParagraph(faq.pregunta).editAsText().setBold(true);
      cuerpo.appendParagraph(faq.respuesta || '');
    });
  }

  const pie = cuerpo.appendParagraph(
    'Generado con ManualIA el ' + Utilities.formatDate(new Date(), 'America/Lima', 'dd/MM/yyyy HH:mm') +
      '. Revisado y publicado por una persona del equipo.'
  );
  pie.editAsText().setFontSize(9).setForegroundColor('#64748B');

  // Google Docs deja un párrafo vacío al inicio tras clear(): se elimina si sobra.
  const primero = cuerpo.getChild(0);
  if (primero.getType() === DocumentApp.ElementType.PARAGRAPH && primero.asParagraph().getText() === '' && cuerpo.getNumChildren() > 1) {
    primero.removeFromParent();
  }
}

function seccion(cuerpo, texto) {
  cuerpo.appendParagraph(texto).setHeading(DocumentApp.ParagraphHeading.HEADING2);
}

function estilizarTablaClaveValor(tabla) {
  tabla.setBorderColor('#E2E8F0');
  for (let i = 0; i < tabla.getNumRows(); i++) {
    const clave = tabla.getRow(i).getCell(0);
    clave.setBackgroundColor(COLOR_FICHA).setWidth(130);
    clave.editAsText().setBold(true);
  }
}

function estilizarCabecera(fila) {
  for (let i = 0; i < fila.getNumCells(); i++) {
    const celda = fila.getCell(i).setBackgroundColor(COLOR_PRIMARIO);
    celda.editAsText().setBold(true).setForegroundColor('#FFFFFF');
  }
}

// ---------------------------------------------------------------------------
// Correo y respuesta
// ---------------------------------------------------------------------------

function enviarCorreo(destinatarios, sop, url, esActualizacion) {
  const asunto = (esActualizacion ? 'Manual actualizado: ' : 'Nuevo manual publicado: ') + sop.titulo;
  const html =
    '<div style="font-family:Arial,sans-serif;max-width:480px;color:#0F172A">' +
    '<h2 style="color:' + COLOR_PRIMARIO + '">' + escaparHtml(asunto) + '</h2>' +
    '<p><strong>Área:</strong> ' + escaparHtml(sop.area || '') + '</p>' +
    '<p>' + escaparHtml(sop.objetivo || '') + '</p>' +
    '<p><a href="' + url + '" style="display:inline-block;padding:10px 18px;background:' + COLOR_PRIMARIO +
    ';color:#fff;border-radius:8px;text-decoration:none">Abrir el manual</a></p>' +
    '<p style="font-size:12px;color:#64748B">ManualIA · Inmobiliaria Valle Verde (demo)</p></div>';

  MailApp.sendEmail({ to: destinatarios.join(','), subject: asunto, htmlBody: html, name: 'ManualIA' });
}

/** Correo de la cuenta (verificación / recuperación). El HTML lo arma y escapa el backend. */
function enviarCorreoDeCuenta(datos) {
  const para = String(datos.para || '').trim();
  if (!/^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$/.test(para)) throw new Error('Correo de destino inválido');
  if (typeof datos.asunto !== 'string' || !datos.asunto.trim()) throw new Error('Falta el asunto');
  if (typeof datos.html !== 'string' || !datos.html) throw new Error('Falta el contenido');
  MailApp.sendEmail({ to: para, subject: datos.asunto.slice(0, 200), htmlBody: datos.html, name: 'ManualIA' });
}

function escaparHtml(texto) {
  return String(texto)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function responder(objeto) {
  return ContentService.createTextOutput(JSON.stringify(objeto)).setMimeType(ContentService.MimeType.JSON);
}
