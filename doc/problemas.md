# Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `Package 'uji_escenarios' not found` | Compila y ejecuta `source install/setup.bash` en esa terminal |
| La ventana 3D no se abre | Repite `xhost +SI:localuser:root` fuera del contenedor o usa `grafico:=false` |
| Docker da un error sobre `gpus` | No hay NVIDIA Container Toolkit: usa `docker compose up -d sin-gpu` |
| `Failed to find a free participant index` | Quedan nodos de una ejecución anterior. Sal y ejecuta `docker restart robotica` |
| El robot no se mueve | Mira qué controladores están activos. Espera a que terminen de arrancar antes de lanzar tu solución |
| `Can't activate controller 'magnetometer_broadcaster'` | Aviso conocido del BlueBoat. No afecta a los ejercicios |
| `El rosbag no tiene mensajes en …` | La grabación empezó tarde o tu nodo no publica en ese topic |
| `El BlueBoat no se ha movido` | En los ejercicios 3 y 5 hay que llamar al servicio `/ejN/empezar` |
| La simulación va a saltos | Usa `calidad:=low`, `resolucion:=0.5` y `rviz:=false` |
| Mis cambios no se aplican | Compila con `--symlink-install` y vuelve a lanzar tu nodo |
| La ventana 3D o las cámaras se congelan | Suele pasar al dibujar sin tarjeta gráfica. Usa `grafico:=false` |
