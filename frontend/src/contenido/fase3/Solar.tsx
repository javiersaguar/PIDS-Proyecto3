import type { Data } from "plotly.js-dist-min";
import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando, TablaDesplegable } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num, pc } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
const HORAS = Array.from({ length: 24 }, (_, i) => i + 0.5);
const MESES = Array.from({ length: 12 }, (_, i) => i + 1);

type T52Datos = {
  resumen: {
    station_id: string; network_id: string; inclinacion: number; acimut: number; base_meteorologica: string; distancia_celda_m: number; modulo: string;
    eje_marquesina_grados: number; altura_sol_filas_grados: number;
    modulo_w: number; m2_por_kwp: number; feb_ac_kwh_kwp: number; feb_dc_kwh_kwp: number; anual_ac_kwh_kwp: number;
    feb_dia_medio_kwh_kwp: number; feb_dia_min_kwh_kwp: number; feb_dia_max_kwh_kwp: number; feb_ac_kwh_modulo: number;
    demanda_feb_kwh: number; modulos_marquesina_minima: number; disposicion: string; kwp_marquesina_minima: number; desfase_feb_min: number;
  };
  alineacion: { mes: number; horas: number; centro_h: number; mediodia_solar_h: number; desfase_min: number }[];
  mensual: { mes: number; ac_kwh_kwp: number; dc_kwh_kwp: number }[];
  dia_medio: { produccion_kwh_kwp: number[]; demanda_kwh: number[] };
  diaria_kwh_kwp: number[];
  pvwatts: { module_type: number; array_type: number; perdidas_pct: number; dc_ac_ratio: number; inv_eff_pct: number };
};

export function T52({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<T52Datos>("fase3/t52_produccion");
  const r = datos?.resumen;
  return <>
    {r && <Cifras cifras={[
      { valor: num(r.feb_ac_kwh_kwp, 1) + " kWh", nombre: "Febrero por kWp", detalle: "AC, año típico de PVWatts · " + num(r.feb_dc_kwh_kwp, 1) + " kWh DC" },
      { valor: num(r.anual_ac_kwh_kwp, 0) + " kWh", nombre: "Año por kWp", detalle: "Sur, " + r.inclinacion + "° de inclinación" },
      { valor: String(r.modulos_marquesina_minima), nombre: "Módulos en la disposición preliminar", detalle: num(r.kwp_marquesina_minima, 2) + " kWp de " + r.modulo_w + " W" },
      { valor: num(r.desfase_feb_min, 1) + " min", nombre: "Desfase con el mediodía", detalle: "672 horas de febrero en hora de Roma" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Producción de referencia para T54, sin corrección horaria por edificios. La disposición de módulos se debe comprobar en obra.">
      {!datos || !r ? <Cargando error={error} /> : <>
        <Bloque titulo="Día medio de febrero: un módulo frente a la estación"
          queMuestra="Energía de un módulo de 445 W en cada hora del día medio de febrero (PVWatts) y energía que pide la estación elegida (T50)."
          porQue="La producción se concentra al mediodía y la demanda por la tarde: la diferencia es lo que tiene que guardar la batería."
          comoLeer="Hora de Roma. La demanda es la media de los 28 días de febrero de 2021; la producción, la del febrero típico."
          conclusiones={[
            "Un módulo da " + num(r.feb_ac_kwh_modulo, 1) + " kWh en febrero frente a " + num(r.demanda_feb_kwh, 2) + " kWh de demanda: sobra energía en el mes, pero no a la hora en que se pide.",
            "Producción diaria entre " + num(r.feb_dia_min_kwh_kwp, 2) + " y " + num(r.feb_dia_max_kwh_kwp, 2) + " kWh/kWp: hay días casi sin sol.",
          ]} fuente="T52_resumen.csv y T52_produccion_hora.csv">
          <Grafica descripcion="Día medio de febrero, producción de un módulo y demanda" alto={320} trazas={[
            { type: "scatter", mode: "lines", name: "Un módulo de " + r.modulo_w + " W", x: HORAS, y: datos.dia_medio.produccion_kwh_kwp.map((v) => v * r.modulo_w / 1000),
              line: { color: "#f2a01e", shape: "hvh", width: 2.4 } },
            { type: "scatter", mode: "lines", name: "Demanda de la estación", x: HORAS, y: datos.dia_medio.demanda_kwh, line: { color: "#306eae", shape: "hvh", width: 2.4 } },
          ]} capa={{ xaxis: { title: { text: "Hora de Roma" }, range: [0, 24], dtick: 3 }, yaxis: { title: { text: "kWh por hora" }, rangemode: "tozero" },
            legend: { orientation: "h", y: -0.25 } }} />
        </Bloque>
        <Bloque titulo="Cada día de febrero" queMuestra="Producción diaria por kWp en el febrero del año típico de PVWatts."
          porQue="Un día nublado deja a la estación sin producción; la batería tiene que cubrirlo o lo pone la red."
          conclusiones={["Media de " + num(r.feb_dia_medio_kwh_kwp, 2) + " kWh/kWp al día."]} fuente="T52_produccion_hora.csv">
          <Grafica descripcion="Producción diaria de febrero" alto={280} trazas={[{ type: "bar", x: datos.diaria_kwh_kwp.map((_, i) => i + 1), y: datos.diaria_kwh_kwp,
            marker: { color: "#f2a01e" }, name: "kWh/kWp" }]} capa={{ xaxis: { title: { text: "Día de febrero" } }, yaxis: { title: { text: "kWh AC por kWp" } } }} />
        </Bloque>
        <TablaDesplegable titulo="Instalación y consulta" cabeceras={["Parámetro", "Valor", "Fuente"]} filas={[
          ["Módulo", r.modulo + ", " + r.modulo_w + " W, " + num(r.m2_por_kwp, 2) + " m²/kWp", "Ficha del fabricante, versión 2026_A"],
          ["Orientación", "Sur, " + r.inclinacion + "°", "Inclinación óptima anual de PVGIS para la estación"],
          ["Pérdidas · DC/AC · inversor", num(datos.pvwatts.perdidas_pct, 2) + " % · " + num(datos.pvwatts.dc_ac_ratio, 1) + " · " + datos.pvwatts.inv_eff_pct + " %", "Valores por defecto del manual de PVWatts (Dobos, 2014)"],
          ["Tipo de módulo y montaje", "Premium (" + datos.pvwatts.module_type + "), bastidor abierto (" + datos.pvwatts.array_type + ")", "Coeficiente de −0,29 %/°C; marquesina ventilada"],
          ["Base meteorológica", r.base_meteorologica + " · celda a " + num(r.distancia_celda_m, 0) + " m", "Respuesta de PVWatts v8"],
          ["Marquesina mínima", r.modulos_marquesina_minima + " módulos en " + r.disposicion + " · " + num(r.kwp_marquesina_minima, 2) + " kWp", "Eje de " + r.eje_marquesina_grados + "° y separación entre filas para sol a " + r.altura_sol_filas_grados + "°"],
        ]} />
        <TablaDesplegable titulo="Alineación con el mediodía solar por mes" numericas={[1, 2, 3, 4]}
          cabeceras={["Mes", "Horas", "Centro de la producción (h)", "Mediodía solar (h)", "Desfase (min)"]}
          filas={datos.alineacion.map((a) => [a.mes, a.horas, num(a.centro_h, 2), num(a.mediodia_solar_h, 2), num(a.desfase_min, 1)])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T52_produccion_pvwatts.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}

type Contraste = { serie: string; nombre: string; feb_kwh_kwp: number; anual_kwh_kwp: number; feb_dia_medio: number; desfase_min: number | null;
  feb_sd_entre_anos: number | null; feb_vs_pvwatts_pct: number };
type T53Datos = {
  contraste: Contraste[]; mensual: Record<string, number>[];
  fuentes: { fuente: string; radiacion: string; periodo: string; reloj: string; cada_valor: string; horizonte: string }[];
  dias_ordenados: Record<string, number[]>;
};
const ESTILO: Record<string, { color: string; dash?: "dot" }> = {
  pvwatts_tmy: { color: "#d43" }, pvlib_clima_pvwatts: { color: "#d43", dash: "dot" }, pvlib_tmy_pvgis: { color: "#306eae", dash: "dot" },
  pvgis_2021: { color: "#3a8a4f" }, pvlib_pvgis_2021: { color: "#3a8a4f", dash: "dot" },
};

export function T53({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<T53Datos>("fase3/t53_contraste");
  const c = Object.fromEntries((datos?.contraste ?? []).map((x) => [x.serie, x]));
  const listo = datos && c.pvwatts_tmy && c.pvgis_largo_plazo;
  return <>
    {listo && <Cifras cifras={[
      { valor: num(c.pvwatts_tmy.feb_kwh_kwp, 1), nombre: "PVWatts, febrero típico", detalle: "kWh/kWp · serie de diseño" },
      { valor: num(c.pvgis_largo_plazo.feb_kwh_kwp, 1), nombre: "PVGIS, media 2005–2023", detalle: "± " + num(c.pvgis_largo_plazo.feb_sd_entre_anos ?? 0, 1) + " entre años" },
      { valor: num(c.pvgis_2021.feb_kwh_kwp, 1), nombre: "PVGIS, febrero de 2021", detalle: "El mes de los viajes" },
      { valor: pc(c.pvlib_clima_pvwatts.feb_vs_pvwatts_pct, 1), nombre: "pvlib frente a PVWatts", detalle: "Mismo clima: el modelo coincide" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Alejandro Cuevas" objetivo={tarea.objetivo}
      valor="Compara fuentes meteorológicas y modelos para definir sensibilidades de generación.">
      {!listo ? <Cargando error={error} /> : <>
        <Bloque titulo="Producción de cada mes según la fuente" queMuestra="kWh AC por kWp de cada mes con la misma instalación en cinco series y la media de PVGIS de 2005–2023 con su desviación entre años."
          porQue="La producción mensual varía con la fuente, el año y el modelo."
          comoLeer="Las líneas de puntos son pvlib con el clima de la línea continua del mismo color."
          conclusiones={[
            "pvlib con el clima de PVWatts se separa un " + pc(c.pvlib_clima_pvwatts.feb_vs_pvwatts_pct, 1) + " en febrero. La proximidad en este ensayo ayuda a interpretar el cambio de fuente meteorológica.",
            "PVWatts queda un " + pc(100 * (1 - c.pvwatts_tmy.feb_kwh_kwp / c.pvgis_largo_plazo.feb_kwh_kwp), 0) + " por debajo de la media de PVGIS en febrero. PVGIS estima más producción en febrero de 2021 (" +
              pc(c.pvgis_2021.feb_vs_pvwatts_pct, 0) + " sobre PVWatts). El rango compara series y no estima la producción mínima.",
          ]} fuente="T53_mensual.csv">
          <Grafica descripcion="Producción mensual por fuente" alto={360} trazas={[
            ...Object.entries(ESTILO).map(([k, e]): Data => ({ type: "scatter", mode: "lines+markers", name: c[k]?.nombre ?? k, x: MESES,
              y: datos.mensual.map((m) => m[k]), line: { color: e.color, dash: e.dash, width: k === "pvwatts_tmy" ? 2.6 : 1.6 }, marker: { size: 5 } })),
            { type: "scatter", mode: "markers", name: "PVGIS · media 2005–2023", x: MESES, y: datos.mensual.map((m) => m.pvgis_largo_plazo),
              error_y: { type: "data", array: datos.mensual.map((m) => m.pvgis_sd), visible: true }, marker: { color: "#306eae", symbol: "square", size: 8 } },
          ]} capa={{ xaxis: { title: { text: "Mes" }, dtick: 1 }, yaxis: { title: { text: "kWh AC por kWp" } }, legend: { orientation: "h", y: -0.3 } }} />
        </Bloque>
        <Bloque titulo="Días de febrero ordenados" queMuestra="Producción diaria de febrero de menor a mayor en tres climas."
          porQue="La batería se dimensiona para los días malos, no para la media."
          conclusiones={["El febrero típico de PVWatts tiene más días flojos que febrero de 2021 y que el año típico de PVGIS."]} fuente="T53_contraste.csv">
          <Grafica descripcion="Días de febrero ordenados por producción" alto={300} trazas={Object.entries(datos.dias_ordenados).map(([k, v]): Data => ({
            type: "scatter", mode: "lines", name: c[k]?.nombre ?? k, x: v.map((_, i) => i + 1), y: v, line: { color: ESTILO[k]?.color, dash: ESTILO[k]?.dash } }))}
            capa={{ xaxis: { title: { text: "Días ordenados" } }, yaxis: { title: { text: "kWh AC por kWp y día" }, rangemode: "tozero" }, legend: { orientation: "h", y: -0.3 } }} />
        </Bloque>
        <TablaDesplegable titulo="Febrero y año por serie" numericas={[1, 2, 3, 4, 5]}
          cabeceras={["Serie", "Febrero (kWh/kWp)", "Frente a PVWatts", "Día medio", "Año (kWh/kWp)", "Desfase (min)"]}
          filas={datos.contraste.map((x) => [x.nombre, num(x.feb_kwh_kwp, 1), pc(x.feb_vs_pvwatts_pct, 1), num(x.feb_dia_medio, 2), num(x.anual_kwh_kwp, 0),
            x.desfase_min == null ? "—" : num(x.desfase_min, 1)])} />
        <TablaDesplegable titulo="Base de radiación y convención horaria de cada fuente" cabeceras={["Fuente", "Radiación", "Periodo", "Reloj", "Cada valor", "Horizonte"]}
          filas={datos.fuentes.map((f) => [f.fuente, f.radiacion, f.periodo, f.reloj, f.cada_valor, f.horizonte])} />
        <p className="fuente"><a href={BASE + "estacion_recarga/T53_contraste_solar.ipynb"}>Notebook ejecutado y resultados</a> · PVGIS © Unión Europea</p>
      </>}
    </Seccion>
  </>;
}
