import { Bloque } from "../../componentes/Bloque";
import { Cifras } from "../../componentes/Cifras";
import { Cargando } from "../../componentes/Controles";
import { Grafica } from "../../componentes/Grafica";
import { Seccion } from "../../componentes/Seccion";
import { useDatos } from "../../datos";
import { num } from "../../formato";

type Tarea = { id: string; titulo: string; objetivo: string };
const BASE = "https://github.com/javiersaguar/PIDS-Proyecto3/blob/main/";
type Caso = {
  caso: string; evitada_kwh: number; ahorro_eur: number; inversion_pv_eur: number;
  inversion_baja_eur: number; inversion_alta_eur: number; co2_evitado_kg: number;
  anios_baja: number; anios_alta: number; opex_eur: number;
};
type Datos = { casos: Caso[] };

export function T59({ tarea }: { tarea: Tarea }) {
  const { datos, error } = useDatos<Datos>("fase3/t59_coste");
  const ano = datos?.casos.find((c) => c.caso === "ano_repetido");
  const feb = datos?.casos.find((c) => c.caso === "febrero_diseno");
  return <>
    {ano && feb && <Cifras cifras={[
      { valor: num(ano.inversion_pv_eur, 0) + " €", nombre: "Cubierta", detalle: "1,62 €/Wp, sin IVA" },
      { valor: num(ano.inversion_baja_eur - ano.inversion_pv_eur, 0) + "–" + num(ano.inversion_alta_eur - ano.inversion_pv_eur, 0) + " €", nombre: "Batería de 4 kWh", detalle: "400–1200 €/kWh" },
      { valor: num(ano.anios_baja, 0) + "–" + num(ano.anios_alta, 0) + " años", nombre: "Recuperación si febrero se repite", detalle: num(ano.ahorro_eur, 0) + " €/año tras la operación" },
      { valor: num(feb.co2_evitado_kg, 1) + " kg", nombre: "CO₂ evitado en febrero", detalle: num(ano.co2_evitado_kg, 0) + " kg si el mes se repite" },
    ]} />}
    <Seccion id={tarea.id} tarea={tarea.id.toUpperCase()} titulo={tarea.titulo} responsable="Javier Saguar" objetivo={tarea.objetivo}
      valor="Separa la inversión de la operación. Los precios son publicados y no son la ficha de BeePlanet.">
      {!datos || !ano ? <Cargando error={error} /> : <>
        <Bloque titulo="Inversión frente a treinta años de ahorro" queMuestra="Lo que cuesta el diseño, en el rango bajo y en el alto de la batería, y el ahorro de treinta años si la demanda de febrero se repite."
          porQue="Treinta años es la vida que ETIP PV usa para una cubierta en tejado. El ahorro es la electricidad que deja de comprarse, menos la operación."
          comoLeer="Euros. El vertido no se cobra. El año repetido no es una previsión de la demanda."
          conclusiones={[
            "La cubierta son " + num(ano.inversion_pv_eur, 0) + " €. Con la batería, la inversión va de " + num(ano.inversion_baja_eur, 0) + " a " + num(ano.inversion_alta_eur, 0) + " €.",
            "El ahorro anual, " + num(ano.ahorro_eur, 0) + " €, no recupera esa inversión en treinta años.",
          ]} fuente="T59_coste.csv">
          <Grafica descripcion="Inversión y ahorro acumulado" alto={300} trazas={[{
            type: "bar", x: ["Inversión baja", "Inversión alta", "Ahorro de 30 años"],
            y: [ano.inversion_baja_eur, ano.inversion_alta_eur, ano.ahorro_eur * 30],
            marker: { color: ["#2e7d4f", "#7a4ea3", "#e39b2b"] },
          }]} capa={{ yaxis: { title: { text: "Euros" }, rangemode: "tozero" }, showlegend: false }} />
        </Bloque>
        <p className="fuente">ETIP PV (1,62 €/Wp y 10 €/kWp al año), McKinsey (400 a más de 1200 €/kWh), Eurostat nrg_pc_204 (0,3111 €/kWh) e ISPRA (192,6 g CO₂/kWh).
          {" "}<a href={BASE + "estacion_recarga/T59_coste.ipynb"}>Notebook ejecutado y resultados</a></p>
      </>}
    </Seccion>
  </>;
}
