
# Plan de calidad – Sistema inteligente para la prevención de fatiga visual



## 1. Plan de calidad

Los siguientes umbrales son propuestas iniciales que deberán validarse con el equipo según las capacidades del hardware y las pruebas que puedan realizarse.

| Atributo | Estándar (umbral de aceptación) | Cómo se verifica | Quién y cuándo | Si falla |
|---|---|---|---|---|
| **Precisión funcional** | El detector de parpadeos debe alcanzar al menos un 85% de precisión en un conjunto de 100 muestras de video etiquetadas. Las mediciones de iluminación deben presentar una desviación máxima del 15% respecto a un instrumento de referencia. | Comparación de resultados del algoritmo con muestras previamente etiquetadas y comparación de lecturas del BH1750 con un luxómetro de referencia. | Responsable de IA y responsable de IoT, durante las pruebas de cada módulo y antes de la integración. | Se ajustan los algoritmos, parámetros de detección o calibración de los sensores y se repiten las pruebas. |
| **Rendimiento** | Las pantallas principales deben cargar en menos de 2 segundos en al menos el 95% de 50 mediciones. Las alertas deben generarse y notificarse en un máximo de 3 segundos en al menos el 95% de 30 pruebas. | Medición de tiempos de carga de la interfaz y del tiempo transcurrido entre la generación de un evento y la recepción de su alerta. | Responsable de desarrollo e integración, durante las pruebas de rendimiento y antes de cada entrega. | Se identifica el cuello de botella, se optimiza el procesamiento o la comunicación MQTT y se repiten las mediciones. |
| **Confiabilidad e integración** | El sistema debe completar una prueba continua de 60 minutos sin fallos críticos. La comunicación MQTT debe entregar correctamente al menos el 99% de 100 mensajes enviados. | Prueba de funcionamiento continuo, registro de errores y comparación de mensajes enviados y recibidos entre el ESP32 y el sistema integrado. | Responsable de IoT y líder técnico, durante la integración y las pruebas del sistema completo. | Se registra el error, se identifica el módulo responsable y se corrige antes de aprobar la integración. |
| **Usabilidad** | Al menos 4 de cada 5 usuarios nuevos deben completar la tarea principal de consultar su estado visual y comprender una recomendación sin recibir ayuda. | Prueba de uso con cinco personas que no hayan participado en el desarrollo, observando si completan las tareas propuestas. | Equipo de desarrollo, durante las demostraciones y validaciones de la interfaz. | Se identifican las dificultades de navegación, se ajustan los elementos de la interfaz y se realiza una nueva prueba. |


## Matriz de acciones correctivas

| Atributo | Incumplimiento detectado | Acción correctiva |
|---|---|---|
| Precisión funcional | La detección de parpadeos es inferior al 85 % en los videos evaluados. | Revisar el procesamiento de imágenes, ajustar los parámetros del algoritmo y realizar un nuevo entrenamiento o calibración si corresponde. |
| Precisión funcional (IoT) | El sensor BH1750 presenta una desviación superior al 15 % respecto al luxómetro. | Revisar las conexiones, verificar la ubicación del sensor y realizar una nueva calibración. |
| Rendimiento | Las pantallas tardan 2 segundos o más en responder en más del 5 % de las mediciones. | Optimizar las consultas, reducir operaciones innecesarias y mejorar los tiempos de procesamiento. |
| Rendimiento | Las alertas tardan más de 3 segundos en generarse en más del 5 % de las pruebas. | Revisar la comunicación entre los componentes, optimizar el procesamiento y reducir retrasos en el envío de alertas. |
| Confiabilidad | El sistema presenta fallos críticos durante la prueba continua de 60 minutos. | Revisar los registros de errores, corregir los fallos de ejecución y realizar nuevamente la prueba de estabilidad. |
| Integración | La comunicación MQTT presenta una tasa de entrega inferior al 99 % en 100 mensajes. | Revisar la configuración del broker, la conexión de la ESP32 y los mecanismos de publicación y recepción de mensajes. |
| Usabilidad | Menos de 4 de los 5 usuarios completan la tarea sin ayuda. | Mejorar la interfaz, simplificar la navegación y realizar nuevas pruebas con usuarios. |      
|---