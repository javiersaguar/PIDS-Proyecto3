import { useEffect, useState } from "react";

function minutosYSegundos(segundos: number) {
  const dosDigitos = (n: number) => String(n).padStart(2, "0");
  return `${dosDigitos(Math.floor(segundos / 60))}:${dosDigitos(segundos % 60)}`;
}

type Props = {
  inicio: number | undefined;
  limite: number;
  escala: number;
  oscuro: boolean;
  comenzar: () => void;
};

export function Cronometro({ inicio, limite, escala, oscuro, comenzar }: Props) {
  const [segundos, setSegundos] = useState(0);

  useEffect(() => {
    if (inicio === undefined) {
      setSegundos(0);
      return;
    }
    // Medir desde el inicio evita perder tiempo si el navegador retrasa las actualizaciones.
    const actualizar = () => setSegundos(Math.floor((performance.now() - inicio) / 1000));
    actualizar();
    const intervalo = window.setInterval(actualizar, 200);
    return () => clearInterval(intervalo);
  }, [inicio]);

  const tarde = segundos > limite;
  const previsto = minutosYSegundos(limite);
  const estado = `${tarde ? "Fuera de tiempo. " : ""}Fin previsto de la lámina a los ${previsto}.`;

  return (
    <div className="lienzo capa-cronometro" data-oscuro={oscuro || undefined} style={{ transform: `translate(-50%, -50%) scale(${escala})` }}>
      {inicio === undefined ? (
        <button type="button" className="cronometro" title="Iniciar cronómetro (C)" aria-label="Iniciar cronómetro"
          onClick={(e) => { e.stopPropagation(); comenzar(); }}>
          00:00
        </button>
      ) : (
        <span className="cronometro" role="timer" aria-label="Tiempo transcurrido" data-tarde={tarde || undefined}
          title={estado} onClick={(e) => e.stopPropagation()}>
          {minutosYSegundos(segundos)}
        </span>
      )}
    </div>
  );
}
