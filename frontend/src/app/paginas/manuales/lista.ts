import { DatePipe } from '@angular/common';
import { Component, OnDestroy, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { mensajeDeError } from '../../core/errores';
import { ManualesService } from '../../core/manuales.service';
import { EstadoManual, ManualResumen } from '../../core/modelos';
import { ToastService } from '../../core/toast.service';

@Component({
  selector: 'app-lista-manuales',
  imports: [RouterLink, DatePipe],
  template: `
    <div class="pagina-cabecera">
      <div>
        <h1>Manuales</h1>
        <p class="texto-suave">Procedimientos de Inmobiliaria Valle Verde.</p>
      </div>
      <a routerLink="/manuales/nuevo" class="btn btn-primario">
        <span class="icono" aria-hidden="true">auto_awesome</span> Nuevo manual
      </a>
    </div>

    <div class="filtros">
      <label class="buscador">
        <span class="icono" aria-hidden="true">search</span>
        <span class="solo-lectores">Buscar manuales</span>
        <input
          type="search"
          placeholder="Buscar por título u objetivo…"
          [value]="busqueda()"
          (input)="buscar($any($event.target).value)"
        />
      </label>
      <label class="selector">
        <span class="solo-lectores">Estado</span>
        <select [value]="estado()" (change)="cambiarEstado($any($event.target).value)">
          <option value="">Todos los estados</option>
          <option value="borrador">Borradores</option>
          <option value="publicado">Publicados</option>
        </select>
      </label>
    </div>

    @if (areas().length > 1) {
      <div class="chips-filtro" role="group" aria-label="Filtrar por área">
        <button type="button" class="chip-filtro" [class.activo]="!area()" (click)="area.set('')">
          Todas
        </button>
        @for (a of areas(); track a) {
          <button
            type="button"
            class="chip-filtro"
            [class.activo]="area() === a"
            (click)="area.set(a)"
          >
            {{ a }}
          </button>
        }
      </div>
    }

    @if (cargando()) {
      <div class="grilla" aria-busy="true" aria-label="Cargando manuales">
        @for (i of [1, 2, 3, 4, 5, 6]; track i) {
          <div class="tarjeta-manual esqueleto-tarjeta">
            <span class="esqueleto" style="width: 40%"></span>
            <span class="esqueleto esqueleto-titulo"></span>
            <span class="esqueleto"></span>
            <span class="esqueleto" style="width: 70%"></span>
          </div>
        }
      </div>
    } @else if (visibles().length === 0) {
      <div class="vacio">
        <span class="icono icono-grande" aria-hidden="true">note_stack</span>
        @if (hayFiltros()) {
          <h2>Sin resultados</h2>
          <p>Ningún manual coincide con los filtros.</p>
        } @else {
          <h2>Aún no hay manuales</h2>
          <p>Pega las notas de un proceso y la IA lo convertirá en un manual claro.</p>
          <a routerLink="/manuales/nuevo" class="btn btn-primario">Crear el primero</a>
        }
      </div>
    } @else {
      <div class="grilla">
        @for (m of visibles(); track m.id) {
          <a class="tarjeta-manual" [routerLink]="['/manuales', m.id]">
            <div class="tarjeta-meta">
              <span class="chip">{{ m.area }}</span>
              <span class="estado estado-{{ m.estado }}">{{ m.estado }}</span>
            </div>
            <h2 class="tarjeta-titulo">{{ m.titulo }}</h2>
            <p class="tarjeta-objetivo">{{ m.objetivo }}</p>
            <p class="tarjeta-pie">
              <span class="icono" aria-hidden="true">{{
                m.fuente === 'audio' ? 'mic' : 'notes'
              }}</span>
              Actualizado {{ m.actualizado_en | date: 'd MMM y, HH:mm' }}
            </p>
          </a>
        }
      </div>
    }
  `,
})
export class ListaManuales implements OnDestroy {
  private readonly servicio = inject(ManualesService);
  private readonly toast = inject(ToastService);

  protected readonly manuales = signal<ManualResumen[]>([]);
  protected readonly cargando = signal(true);
  protected readonly busqueda = signal('');
  protected readonly estado = signal<EstadoManual | ''>('');
  protected readonly area = signal('');

  protected readonly areas = computed(() =>
    [...new Set(this.manuales().map((m) => m.area))].sort(),
  );
  protected readonly visibles = computed(() => {
    const area = this.area();
    return area ? this.manuales().filter((m) => m.area === area) : this.manuales();
  });
  protected readonly hayFiltros = computed(
    () => !!(this.busqueda() || this.estado() || this.area()),
  );

  private temporizador?: ReturnType<typeof setTimeout>;
  private ultimaPeticion = 0;

  constructor() {
    this.cargar();
  }

  buscar(texto: string): void {
    this.busqueda.set(texto);
    clearTimeout(this.temporizador);
    this.temporizador = setTimeout(() => this.cargar(), 300); // espera a que deje de escribir
  }

  cambiarEstado(estado: EstadoManual | ''): void {
    this.estado.set(estado);
    this.cargar();
  }

  private cargar(): void {
    const peticion = ++this.ultimaPeticion;
    this.cargando.set(true);
    this.servicio.listar({ q: this.busqueda().trim(), estado: this.estado() }).subscribe({
      next: (lista) => {
        if (peticion !== this.ultimaPeticion) return; // llegó tarde: ya hay una búsqueda más nueva
        this.manuales.set(lista);
        if (this.area() && !lista.some((m) => m.area === this.area())) this.area.set('');
        this.cargando.set(false);
      },
      error: (e) => {
        this.toast.error(mensajeDeError(e));
        this.cargando.set(false);
      },
    });
  }

  ngOnDestroy(): void {
    clearTimeout(this.temporizador);
  }
}
