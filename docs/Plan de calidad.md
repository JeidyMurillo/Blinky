
# Plan de calidad – Sistema inteligente para la prevención de fatiga visual



## 1. Plan de calidad

Los umbrales que coinciden con un criterio de éxito del [Acta de Constitución](Acta_de_Constitución_de_Proyecto.md) usan la misma meta y el mismo tamaño de prueba del Acta. Los demás son estándares internos del equipo.

| Atributo | Estándar (umbral de aceptación) | Cómo se verifica | Quién y cuándo | Si falla |
|---|---|---|---|---|
| **Precisión funcional** | El detector de parpadeos debe alcanzar al menos un 85 % de exactitud por evento (TP / (TP + FP + FN)) frente a un conteo manual, en sesiones con al menos 3 usuarios (criterio de éxito 1 del Acta). Las mediciones de iluminación deben presentar una desviación máxima del 15% respecto a un instrumento de referencia. | Comparación de los parpadeos detectados con los etiquetados a mano (`tools/record_ear.py` y `tools/blink_eval.py`) y comparación de lecturas del BH1750 con un luxómetro de referencia. | Responsable de IA y responsable de IoT, durante las pruebas de cada módulo y antes de la integración. | Se ajustan los algoritmos, parámetros de detección o calibración de los sensores y se repiten las pruebas. |
| **Rendimiento** | Las pantallas principales deben cargar en menos de 2 segundos en al menos el 95% de 50 mediciones. Las alertas deben aparecer en el dashboard en menos de 1 segundo desde que el motor de decisión genera la recomendación, en al menos el 95 % de 20 pruebas (criterio de éxito 4 del Acta). | Medición de tiempos de carga de la interfaz y del tiempo transcurrido entre la generación de un evento y la recepción de su alerta. | Responsable de desarrollo e integración, durante las pruebas de rendimiento y antes de cada entrega. | Se identifica el cuello de botella, se optimiza el procesamiento o la comunicación MQTT y se repiten las mediciones. |
| **Confiabilidad e integración** | El sistema debe completar una prueba continua de 60 minutos sin fallos críticos. La comunicación MQTT debe entregar correctamente al menos el 99 % de 100 mensajes enviados, con latencia ESP32 → PC menor a 2 s en el percentil 95 durante una prueba continua de 10 minutos (criterio de éxito 2 del Acta). | Prueba de funcionamiento continuo, registro de errores y comparación de mensajes enviados y recibidos entre el ESP32 y el sistema integrado. | Responsable de IoT y líder técnico, durante la integración y las pruebas del sistema completo. | Se registra el error, se identifica el módulo responsable y se corrige antes de aprobar la integración. |
| **Usabilidad** | Al menos 4 de cada 5 usuarios nuevos deben completar la tarea principal de consultar su estado visual y comprender una recomendación sin recibir ayuda. | Prueba de uso con cinco personas que no hayan participado en el desarrollo, observando si completan las tareas propuestas. | Equipo de desarrollo, durante las demostraciones y validaciones de la interfaz. | Se identifican las dificultades de navegación, se ajustan los elementos de la interfaz y se realiza una nueva prueba. |


## Matriz de acciones correctivas

| Atributo | Incumplimiento detectado | Acción correctiva |
|---|---|---|
| Precisión funcional | La exactitud de detección de parpadeos es inferior al 85 % en las sesiones con usuarios. | Revisar el procesamiento de imágenes, ajustar los parámetros del detector (`min_closed_frames`, `calibration_ratio`) y repetir la calibración y las sesiones fallidas. |
| Precisión funcional (IoT) | El sensor BH1750 presenta una desviación superior al 15 % respecto al luxómetro. | Revisar las conexiones, verificar la ubicación del sensor y realizar una nueva calibración. |
| Rendimiento | Las pantallas tardan 2 segundos o más en responder en más del 5 % de las mediciones. | Optimizar las consultas, reducir operaciones innecesarias y mejorar los tiempos de procesamiento. |
| Rendimiento | Las alertas tardan 1 segundo o más en aparecer en más del 5 % de las 20 pruebas. | Revisar la comunicación entre los componentes, optimizar el procesamiento y reducir retrasos en el envío de alertas. |
| Confiabilidad | El sistema presenta fallos críticos durante la prueba continua de 60 minutos. | Revisar los registros de errores, corregir los fallos de ejecución y realizar nuevamente la prueba de estabilidad. |
| Integración | La comunicación MQTT presenta una tasa de entrega inferior al 99 % en 100 mensajes, o una latencia P95 de 2 s o más en la prueba de 10 minutos. | Revisar la configuración del broker, la conexión de la ESP32 y los mecanismos de publicación y recepción de mensajes. |
| Usabilidad | Menos de 4 de los 5 usuarios completan la tarea sin ayuda. | Mejorar la interfaz, simplificar la navegación y realizar nuevas pruebas con usuarios. |
