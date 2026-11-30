/**
 * Notas de ejemplo de la empresa FICTICIA "Inmobiliaria Valle Verde".
 * Sirven para probar rápido el generador; no son datos reales.
 */
export interface EjemploNotas {
  titulo: string;
  area: string;
  notas: string;
}

export const EJEMPLOS: EjemploNotas[] = [
  {
    titulo: 'Registrar un lead',
    area: 'Ventas',
    notas: `Registrar un lead nuevo. Cuando llega un contacto por WhatsApp, Facebook o la web, el asesor lo anota el mismo día en la hoja de leads con nombre, teléfono, de dónde vino y qué lote le interesa. Si el número ya está en la hoja, no se duplica: se agrega una nota con la fecha. Después el asesor le escribe por WhatsApp para presentarse en menos de 2 horas. Ojo: nunca guardar el DNI en la hoja de leads.`,
  },
  {
    titulo: 'Agendar una visita',
    area: 'Ventas',
    notas: `Agendar una visita a un lote. El asesor confirma con el cliente el día y la hora por WhatsApp, revisa en el calendario compartido que el lote no tenga otra visita a esa hora y registra la visita con nombre y teléfono del cliente. Un día antes le manda un recordatorio con la ubicación. Si el cliente no llega, se marca como "no asistió" en el calendario.`,
  },
  {
    titulo: 'Anular una venta',
    area: 'Administración',
    notas: `Anular una venta. Cuando un cliente se arrepiente después de separar un lote, el asesor revisa que la separación tenga menos de 7 días; si tiene más, no se devuelve el dinero. El asesor llena el formato de anulación y lo manda por correo a Administración. Administración aprueba, registra la anulación en el sistema de ventas y el lote vuelve a estar disponible. Ojo: no borrar al cliente del sistema, solo cambiar su estado. Al final el asesor avisa al cliente por WhatsApp.`,
  },
];

export const AREAS_SUGERIDAS = ['Ventas', 'Administración', 'Operaciones', 'Marketing', 'Legal'];
