// Espejo de los esquemas Pydantic del backend (app/esquemas.py).

export type Rol = 'admin' | 'editor';

export interface Usuario {
  id: string;
  nombre: string;
  email: string;
  rol: Rol;
  verificado: boolean;
}

export interface Mensaje {
  mensaje: string;
}

export interface Paso {
  numero: number;
  accion: string;
  detalle: string;
  responsable: string;
}

export interface PreguntaFrecuente {
  pregunta: string;
  respuesta: string;
}

export interface Sop {
  titulo: string;
  area: string;
  objetivo: string;
  alcance: string;
  responsables: string[];
  requisitos_previos: string[];
  pasos: Paso[];
  advertencias: string[];
  tiempo_estimado_min: number | null;
  preguntas_frecuentes: PreguntaFrecuente[];
}

export type EstadoManual = 'borrador' | 'publicado';

export interface ManualResumen {
  id: string;
  titulo: string;
  area: string;
  objetivo: string;
  estado: EstadoManual;
  fuente: 'audio' | 'texto';
  autor_id: string | null;
  actualizado_en: string;
}

export interface Cita {
  id: string;
  titulo: string;
}

export interface RespuestaPregunta {
  respuesta: string;
  encontrado: boolean;
  citas: Cita[];
}

export interface Manual extends ManualResumen {
  contenido: Sop;
  url_google_doc: string | null;
  creado_en: string;
}
