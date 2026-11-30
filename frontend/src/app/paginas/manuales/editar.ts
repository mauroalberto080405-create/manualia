import { CdkDrag, CdkDragDrop, CdkDragHandle, CdkDropList } from '@angular/cdk/drag-drop';
import { NgTemplateOutlet } from '@angular/common';
import { Component, effect, inject, input, signal, untracked } from '@angular/core';
import {
  FormArray,
  FormControl,
  FormGroup,
  NonNullableFormBuilder,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { switchMap } from 'rxjs';

import { AuthService } from '../../core/auth.service';
import { mensajeDeError } from '../../core/errores';
import { ManualesService } from '../../core/manuales.service';
import { Manual, Sop } from '../../core/modelos';
import { ToastService } from '../../core/toast.service';
import { mensajeConfirmarPublicacion, puedeModificar } from './permisos';

type FormPaso = FormGroup<{
  accion: FormControl<string>;
  detalle: FormControl<string>;
  responsable: FormControl<string>;
}>;
type FormFaq = FormGroup<{ pregunta: FormControl<string>; respuesta: FormControl<string> }>;
type ListaTexto = 'responsables' | 'requisitos_previos' | 'advertencias';

@Component({
  selector: 'app-editar-manual',
  imports: [ReactiveFormsModule, RouterLink, NgTemplateOutlet, CdkDropList, CdkDrag, CdkDragHandle],
  template: `
    <a [routerLink]="['/manuales', id()]" class="volver"
      ><span class="icono" aria-hidden="true">arrow_back</span> Volver al manual</a
    >

    @if (cargando()) {
      <div class="documento esqueleto-documento" aria-busy="true">
        <span class="esqueleto esqueleto-titulo"></span>
        <span class="esqueleto"></span>
        <span class="esqueleto" style="width: 60%"></span>
      </div>
    } @else if (manual()) {
      <form [formGroup]="form" (ngSubmit)="guardar()" class="editor" novalidate>
        <div class="pagina-cabecera">
          <div>
            <h1>Revisar y editar</h1>
            <p class="texto-suave">
              Corrige lo que la IA no entendió y completa lo marcado como <em>(por confirmar)</em>.
            </p>
          </div>
          <div class="acciones">
            <a class="btn btn-secundario" [routerLink]="['/manuales', id()]">Cancelar</a>
            @if (auth.esAdmin()) {
              <button
                type="button"
                class="btn btn-secundario"
                [disabled]="guardando()"
                (click)="guardar(true)"
              >
                <span class="icono" aria-hidden="true">publish</span> Guardar y publicar
              </button>
            }
            <button type="submit" class="btn btn-primario" [disabled]="guardando()">
              @if (guardando()) {
                <span class="spinner" aria-hidden="true"></span>
              }
              Guardar
            </button>
          </div>
        </div>

        <section class="panel">
          <h2>Datos generales</h2>
          <label class="campo">
            <span>Título</span>
            <input type="text" formControlName="titulo" />
            @if (form.controls.titulo.touched && form.controls.titulo.invalid) {
              <small class="campo-error">Entre 3 y 150 caracteres.</small>
            }
          </label>
          <div class="fila">
            <label class="campo">
              <span>Área</span>
              <input type="text" formControlName="area" />
            </label>
            <label class="campo">
              <span>Tiempo estimado (min)</span>
              <input
                type="number"
                min="0"
                formControlName="tiempo_estimado_min"
                placeholder="(por confirmar)"
              />
            </label>
          </div>
          <label class="campo">
            <span>Objetivo</span>
            <textarea rows="2" formControlName="objetivo"></textarea>
          </label>
          <label class="campo">
            <span>Alcance</span>
            <textarea rows="2" formControlName="alcance"></textarea>
          </label>
        </section>

        <section class="panel">
          <div class="panel-cabecera">
            <h2>Pasos</h2>
            <span class="texto-suave"
              >Arrastra <span class="icono" aria-hidden="true">drag_indicator</span> para
              reordenar</span
            >
          </div>
          <ol class="pasos-editor" cdkDropList (cdkDropListDropped)="soltarPaso($event)">
            @for (paso of form.controls.pasos.controls; track paso; let i = $index) {
              <li class="paso-editor" cdkDrag [formGroup]="paso">
                <div class="paso-editor-lado">
                  <button
                    type="button"
                    class="btn-icono asa"
                    cdkDragHandle
                    aria-label="Arrastrar para reordenar"
                  >
                    <span class="icono" aria-hidden="true">drag_indicator</span>
                  </button>
                  <span class="paso-numero">{{ i + 1 }}</span>
                </div>
                <div class="paso-editor-campos">
                  <input
                    type="text"
                    formControlName="accion"
                    placeholder="Acción (ej. Registrar al cliente)"
                    aria-label="Acción del paso {{ i + 1 }}"
                  />
                  <textarea
                    rows="2"
                    formControlName="detalle"
                    placeholder="Detalle"
                    aria-label="Detalle del paso {{ i + 1 }}"
                  ></textarea>
                  <input
                    type="text"
                    formControlName="responsable"
                    placeholder="Responsable"
                    aria-label="Responsable del paso {{ i + 1 }}"
                  />
                </div>
                <button
                  type="button"
                  class="btn-icono"
                  (click)="quitarPaso(i)"
                  [disabled]="form.controls.pasos.length === 1"
                  aria-label="Quitar paso {{ i + 1 }}"
                >
                  <span class="icono" aria-hidden="true">delete</span>
                </button>
              </li>
            }
          </ol>
          <button type="button" class="btn btn-fantasma" (click)="agregarPaso()">
            <span class="icono" aria-hidden="true">add</span> Agregar paso
          </button>
        </section>

        <div class="fila">
          <ng-container
            *ngTemplateOutlet="
              lista;
              context: {
                nombre: 'responsables',
                titulo: 'Responsables',
                placeholder: 'Ej. Asesor comercial',
              }
            "
          />
          <ng-container
            *ngTemplateOutlet="
              lista;
              context: {
                nombre: 'requisitos_previos',
                titulo: 'Antes de empezar',
                placeholder: 'Ej. Acceso al sistema de ventas',
              }
            "
          />
        </div>
        <ng-container
          *ngTemplateOutlet="
            lista;
            context: {
              nombre: 'advertencias',
              titulo: 'Advertencias',
              placeholder: 'Ej. No borrar al cliente del sistema',
            }
          "
        />

        <section class="panel">
          <h2>Preguntas frecuentes</h2>
          @for (faq of form.controls.preguntas_frecuentes.controls; track faq; let i = $index) {
            <div class="faq-editor" [formGroup]="faq">
              <div class="paso-editor-campos">
                <input
                  type="text"
                  formControlName="pregunta"
                  placeholder="Pregunta"
                  aria-label="Pregunta {{ i + 1 }}"
                />
                <textarea
                  rows="2"
                  formControlName="respuesta"
                  placeholder="Respuesta"
                  aria-label="Respuesta {{ i + 1 }}"
                ></textarea>
              </div>
              <button
                type="button"
                class="btn-icono"
                (click)="form.controls.preguntas_frecuentes.removeAt(i)"
                aria-label="Quitar pregunta {{ i + 1 }}"
              >
                <span class="icono" aria-hidden="true">delete</span>
              </button>
            </div>
          }
          <button type="button" class="btn btn-fantasma" (click)="agregarFaq()">
            <span class="icono" aria-hidden="true">add</span> Agregar pregunta
          </button>
        </section>
      </form>

      <ng-template #lista let-nombre="nombre" let-titulo="titulo" let-placeholder="placeholder">
        <section class="panel">
          <h2>{{ titulo }}</h2>
          @for (control of listaDe(nombre).controls; track control; let i = $index) {
            <div class="item-lista">
              <input
                type="text"
                [formControl]="control"
                [placeholder]="placeholder"
                [attr.aria-label]="titulo + ' ' + (i + 1)"
              />
              <button
                type="button"
                class="btn-icono"
                (click)="listaDe(nombre).removeAt(i)"
                [attr.aria-label]="'Quitar ' + (i + 1)"
              >
                <span class="icono" aria-hidden="true">close</span>
              </button>
            </div>
          }
          <button type="button" class="btn btn-fantasma" (click)="agregarItem(nombre)">
            <span class="icono" aria-hidden="true">add</span> Agregar
          </button>
        </section>
      </ng-template>
    }
  `,
})
export class EditarManual {
  readonly id = input.required<string>();

  private readonly fb = inject(NonNullableFormBuilder);
  private readonly servicio = inject(ManualesService);
  protected readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);

  protected readonly manual = signal<Manual | null>(null);
  protected readonly cargando = signal(true);
  protected readonly guardando = signal(false);

  protected readonly form = this.fb.group({
    titulo: ['', [Validators.required, Validators.minLength(3), Validators.maxLength(150)]],
    area: ['', [Validators.required, Validators.maxLength(60)]],
    objetivo: ['', Validators.required],
    alcance: [''],
    tiempo_estimado_min: this.fb.control<number | null>(null, Validators.min(0)),
    responsables: this.fb.array<FormControl<string>>([]),
    requisitos_previos: this.fb.array<FormControl<string>>([]),
    advertencias: this.fb.array<FormControl<string>>([]),
    pasos: this.fb.array<FormPaso>([]),
    preguntas_frecuentes: this.fb.array<FormFaq>([]),
  });

  constructor() {
    effect(() => {
      const id = this.id();
      untracked(() => this.cargar(id));
    });
  }

  protected listaDe(nombre: ListaTexto): FormArray<FormControl<string>> {
    return this.form.controls[nombre];
  }

  agregarItem(nombre: ListaTexto, valor = ''): void {
    this.listaDe(nombre).push(this.fb.control(valor));
  }

  agregarPaso(accion = '', detalle = '', responsable = ''): void {
    this.form.controls.pasos.push(
      this.fb.group({
        accion: [accion, Validators.required],
        detalle: [detalle],
        responsable: [responsable],
      }),
    );
  }

  quitarPaso(indice: number): void {
    if (this.form.controls.pasos.length > 1) this.form.controls.pasos.removeAt(indice);
  }

  soltarPaso(evento: CdkDragDrop<unknown>): void {
    const pasos = this.form.controls.pasos;
    const paso = pasos.at(evento.previousIndex);
    pasos.removeAt(evento.previousIndex);
    pasos.insert(evento.currentIndex, paso);
  }

  agregarFaq(pregunta = '', respuesta = ''): void {
    this.form.controls.preguntas_frecuentes.push(
      this.fb.group({ pregunta: [pregunta], respuesta: [respuesta] }),
    );
  }

  /** Guarda el borrador; si `publicarDespues` (solo admin), además lo publica en Google Docs. */
  guardar(publicarDespues = false): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      this.toast.error(
        'Revisa los campos marcados: el título, el área, el objetivo y cada acción son obligatorios.',
      );
      return;
    }
    const sop = this.aSop();
    const yaPublicado = this.manual()?.estado === 'publicado';
    if (publicarDespues && !confirm(mensajeConfirmarPublicacion(sop.titulo, yaPublicado))) return;

    this.guardando.set(true);
    const guardado$ = this.servicio.actualizar(this.id(), sop);
    const flujo$ = publicarDespues
      ? guardado$.pipe(switchMap(() => this.servicio.publicar(this.id())))
      : guardado$;
    flujo$.subscribe({
      next: () => {
        this.toast.exito(
          publicarDespues
            ? 'Guardado y publicado: se actualizó el Google Doc y se avisó al equipo.'
            : 'Cambios guardados',
        );
        void this.router.navigate(['/manuales', this.id()]);
      },
      error: (e) => {
        this.toast.error(mensajeDeError(e));
        this.guardando.set(false);
      },
    });
  }

  /** Convierte el formulario al esquema SOP del backend, descartando filas vacías. */
  private aSop(): Sop {
    const v = this.form.getRawValue();
    const limpiar = (lista: string[]) => lista.map((t) => t.trim()).filter(Boolean);
    return {
      titulo: v.titulo.trim(),
      area: v.area.trim(),
      objetivo: v.objetivo.trim(),
      alcance: v.alcance.trim(),
      tiempo_estimado_min: v.tiempo_estimado_min ?? null,
      responsables: limpiar(v.responsables),
      requisitos_previos: limpiar(v.requisitos_previos),
      advertencias: limpiar(v.advertencias),
      pasos: v.pasos.map((p, i) => ({
        numero: i + 1,
        accion: p.accion.trim(),
        detalle: p.detalle.trim(),
        responsable: p.responsable.trim(),
      })),
      preguntas_frecuentes: v.preguntas_frecuentes
        .map((f) => ({ pregunta: f.pregunta.trim(), respuesta: f.respuesta.trim() }))
        .filter((f) => f.pregunta),
    };
  }

  private llenar(sop: Sop): void {
    this.form.patchValue({
      titulo: sop.titulo,
      area: sop.area,
      objetivo: sop.objetivo,
      alcance: sop.alcance,
      tiempo_estimado_min: sop.tiempo_estimado_min,
    });
    for (const nombre of ['responsables', 'requisitos_previos', 'advertencias'] as const) {
      this.listaDe(nombre).clear();
      sop[nombre].forEach((valor) => this.agregarItem(nombre, valor));
    }
    this.form.controls.pasos.clear();
    sop.pasos.forEach((p) => this.agregarPaso(p.accion, p.detalle, p.responsable));
    this.form.controls.preguntas_frecuentes.clear();
    sop.preguntas_frecuentes.forEach((f) => this.agregarFaq(f.pregunta, f.respuesta));
  }

  private cargar(id: string): void {
    this.cargando.set(true);
    this.servicio.obtener(id).subscribe({
      next: (m) => {
        if (!puedeModificar(m, this.auth.usuario())) {
          this.toast.error('No tienes permiso para editar este manual.');
          void this.router.navigate(['/manuales', id]);
          return;
        }
        this.manual.set(m);
        this.llenar(m.contenido);
        this.cargando.set(false);
      },
      error: (e) => {
        this.toast.error(mensajeDeError(e));
        void this.router.navigate(['/manuales']);
      },
    });
  }
}
