# 📇 AgendaPro - Guía de Instalación
## Compatible con Manjaro Linux & Kubuntu

---

## 📋 Requisitos
- Python 3.8 o superior
- pip (gestor de paquetes Python)
- Navegador web moderno

---

## 🚀 INSTALACIÓN EN MANJARO LINUX

```bash
# 1. Verificar Python
python --version

# 2. Instalar pip si no está
sudo pacman -S python-pip

# 3. Abrir terminal en la carpeta del proyecto
cd /ruta/a/agenda_contactos

# 4. Crear entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate

# 5. Instalar dependencias
pip install -r requirements.txt

# 6. Ejecutar la aplicación
python app.py

# 7. Abrir en el navegador
# http://localhost:5000
```

---

## 🚀 INSTALACIÓN EN KUBUNTU

```bash
# 1. Verificar Python
python3 --version

# 2. Instalar dependencias del sistema
sudo apt update
sudo apt install python3-pip python3-venv -y

# 3. Abrir terminal en la carpeta del proyecto
cd /ruta/a/agenda_contactos

# 4. Crear entorno virtual (recomendado)
python3 -m venv venv
source venv/bin/activate

# 5. Instalar dependencias
pip install -r requirements.txt

# 6. Ejecutar la aplicación
python3 app.py

# 7. Abrir en el navegador
# http://localhost:5000
```

---

## 🔐 CREDENCIALES POR DEFECTO
- **Usuario:** admin
- **Contraseña:** Admin123!
- **Rol:** Administrador

---

## 📁 ESTRUCTURA DEL PROYECTO

```
agenda_contactos/
├── app.py                  # Aplicación principal Flask
├── schema.sql              # Base de datos (3FN)
├── requirements.txt        # Dependencias Python
├── instance/
│   └── agenda.db          # Base de datos SQLite (se crea automáticamente)
├── static/
│   ├── css/
│   │   └── style.css      # Estilos (Diseño Responsive)
│   ├── js/
│   │   └── app.js         # JavaScript
│   └── uploads/           # Imágenes de contactos
└── templates/
    ├── base.html           # Plantilla base con navbar
    ├── login.html          # Login + Registro + Recuperar
    ├── dashboard.html      # Dashboard con estadísticas
    ├── contactos.html      # Listar/buscar contactos
    ├── form_contacto.html  # Agregar/editar contacto
    ├── categorias.html     # Gestión de categorías
    ├── usuarios.html       # Mantenimiento de usuarios
    ├── papelera.html       # Papelera de reciclaje
    ├── perfil.html         # Perfil de usuario
    ├── bitacora.html       # Bitácora de auditoría
    └── acerca_de.html      # Acerca de la aplicación
```

---

## ✅ MÓDULOS IMPLEMENTADOS

### Módulo 1: Seguridad y Autenticación
- ✅ Login, Registro y Recuperación en la misma ventana (pestañas)
- ✅ Cierre de sesión desde la barra de menú
- ✅ Validación robusta de contraseña (8+ chars, mayús, núm, especial)
- ✅ Encriptación PBKDF2-SHA256 en base de datos
- ✅ Validación de campos vacíos
- ✅ Bloqueo temporal tras 5 intentos fallidos (15 min)
- ✅ Recuperación de contraseña por pregunta secreta
- ✅ Ver/ocultar contraseña con indicador de fortaleza

### Menú Contactos
- ✅ Agregar contacto con imagen
- ✅ Listar contactos (vista de tarjetas)
- ✅ Buscar por nombre, teléfono o email (con imagen)
- ✅ Filtrar por categoría
- ✅ Editar contacto
- ✅ Eliminar contacto (papelera de reciclaje)

### Menú Gestión de Categorías
- ✅ Crear, modificar, eliminar categorías
- ✅ Filtrar contactos por categoría
- ✅ Color por categoría
- ✅ Ícono por categoría (emoji)
- ✅ Categorías predefinidas y personalizadas

### Menú Mantenimiento de Usuarios
- ✅ Editar usuario
- ✅ Cambiar contraseña
- ✅ Activar/desactivar usuario
- ✅ Roles: Administrador y Usuario estándar

### Menú Ayuda
- ✅ Acerca de AgendaPro (info, versión, tecnologías)

### Base de Datos (3FN)
- ✅ Normalizada hasta 3ra Forma Normal
- ✅ 9 tablas: roles, preguntas_secretas, usuarios, categorias, contactos, contacto_categorias, etiquetas, contacto_etiquetas, bitacora_auditoria

### Funcionalidades Técnicas Adicionales
- ✅ Exportación a CSV
- ✅ Bitácora de auditoría
- ✅ Papelera de reciclaje
- ✅ Detección de duplicados (en tiempo real)

### Funcionalidades Visuales Adicionales
- ✅ Dashboard con estadísticas
- ✅ Modo oscuro
- ✅ Favoritos (estrella en contactos)
- ✅ Calendario de fechas especiales (cumpleaños)
- ✅ Etiquetas personalizadas
- ✅ Diseño Responsive (mobile-friendly)

---

## 🗃️ NORMALIZACIÓN 3FN - EXPLICACIÓN

**1FN (Primera Forma Normal):**
- Todos los atributos son atómicos (un solo valor por celda)
- No existen grupos repetitivos
- Ejemplo: `telefono` y `telefono_alt` son campos separados en lugar de una lista

**2FN (Segunda Forma Normal):**
- Todo atributo no clave depende COMPLETAMENTE de la clave primaria
- Eliminamos dependencias parciales con tablas de relación
- Ejemplo: La relación entre contactos y categorías usa la tabla `contacto_categorias` (clave compuesta: contacto_id + categoria_id)

**3FN (Tercera Forma Normal):**
- No existen dependencias transitivas (A→B→C)
- Ejemplo: El nombre del rol NO se almacena en la tabla `usuarios`. En cambio, se usa `rol_id` que referencia a la tabla `roles`. Así, si el nombre de un rol cambia, solo se modifica en un lugar.
- Otro ejemplo: `pregunta_secreta_id` referencia a la tabla `preguntas_secretas` en lugar de duplicar el texto de la pregunta en cada usuario.
