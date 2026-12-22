# Licencia: pendiente de decidir

Este repositorio **todavía no tiene licencia**. Mientras no la tenga, el contenido es «todos los derechos reservados»:
cualquiera puede leerlo en GitHub, pero nadie puede legalmente copiarlo, modificarlo ni reutilizarlo. Si queréis que
otros puedan aprovechar el trabajo, hay que elegir una licencia. La decisión es de los cuatro autores, no de quien
preparó la carpeta.

## Opciones habituales

| Qué | Licencia | Qué permite |
|---|---|---|
| Código (`firmware/`, `pc/`, `scripts/`) | **MIT** | Usar, modificar y redistribuir, también con fines comerciales, citando a los autores. Es la más simple |
| Código, alternativa | Apache-2.0 | Como MIT, con cláusula expresa de patentes |
| Código, alternativa | GPL-3.0 | Quien redistribuya una versión modificada debe publicar su código con la misma licencia |
| CAD, documentos, informe y datos (`cad/`, `docs/`, `informe/`, `datos/`) | **CC BY 4.0** | Copiar y adaptar citando a los autores |
| CAD y documentos, alternativa | CC BY-SA 4.0 | Igual, y las obras derivadas deben compartirse con la misma licencia |
| CAD y documentos, alternativa | CC BY-NC 4.0 | Igual que CC BY, pero sin uso comercial |

Una combinación frecuente en proyectos de robótica de este tipo es **MIT para el código y CC BY 4.0 para el CAD y los
documentos**.

## Antes de decidir

- Deben estar de acuerdo los cuatro autores.
- Comprobad si la universidad o la asignatura ponen alguna condición a la publicación del trabajo.
- Las piezas de `cad/Part/PiezasExternas/` (motor, servo, final de carrera, rodamientos, poleas…) son modelos de
  componentes comerciales. Si alguno se descargó de internet en vez de dibujarlo vosotros, no podéis licenciarlo
  como propio: retiradlo o indicad su origen y su licencia.
- El firmware usa la librería ESP32Encoder y el núcleo Arduino para ESP32, que se descargan al compilar y tienen
  sus propias licencias; no se redistribuyen aquí.

## Cómo aplicarla

1. Cread un archivo `LICENSE` en la raíz con el texto de la licencia del código (GitHub ofrece plantillas con
   «Add file → Create new file → LICENSE → Choose a license template»).
2. Si el CAD y los documentos llevan otra licencia, añadid `LICENSE-docs` con su texto e indicad en el `README.md`
   qué carpeta va con cuál.
3. Sustituid el apartado «License» del `README.md` y borrad este archivo.
