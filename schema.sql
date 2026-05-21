-- ============================================================
-- AGENDA DE CONTACTOS - Base de Datos Normalizada hasta 3FN
-- ============================================================
-- 1FN: Todos los atributos son atómicos, sin grupos repetitivos
-- 2FN: Todo atributo no clave depende completamente de la clave primaria
-- 3FN: No hay dependencias transitivas entre atributos no clave

PRAGMA foreign_keys = ON;

-- ============================================================
-- TABLA: roles
-- Justificación 3FN: rol_nombre no depende de ningún otro campo no clave
-- ============================================================
CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,          -- 'administrador', 'usuario'
    descripcion TEXT
);

-- ============================================================
-- TABLA: preguntas_secretas
-- Justificación 3FN: pregunta es atómica y no tiene dependencia transitiva
-- ============================================================
CREATE TABLE IF NOT EXISTS preguntas_secretas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pregunta TEXT NOT NULL UNIQUE
);

-- ============================================================
-- TABLA: usuarios
-- Justificación 3FN: todos los campos dependen directamente del id
-- rol_id referencia a roles (evita redundancia de datos)
-- ============================================================
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    nombre_completo TEXT NOT NULL,
    rol_id INTEGER NOT NULL DEFAULT 2,
    activo INTEGER NOT NULL DEFAULT 1,    -- 1=activo, 0=inactivo
    intentos_fallidos INTEGER DEFAULT 0,
    bloqueado_hasta DATETIME,
    pregunta_secreta_id INTEGER,
    respuesta_secreta_hash TEXT,
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (rol_id) REFERENCES roles(id),
    FOREIGN KEY (pregunta_secreta_id) REFERENCES preguntas_secretas(id)
);

-- ============================================================
-- TABLA: categorias
-- Justificación 3FN: color e icono dependen solo del id de categoría
-- ============================================================
CREATE TABLE IF NOT EXISTS categorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    color TEXT DEFAULT '#4A90D9',
    icono TEXT DEFAULT '📁',
    es_predefinida INTEGER DEFAULT 0,     -- 1=predefinida, 0=personalizada
    usuario_id INTEGER,                   -- NULL si es predefinida global
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

-- ============================================================
-- TABLA: contactos
-- Justificación 3FN: todos los campos dependen solo del id
-- usuario_id garantiza que cada contacto pertenece a un usuario
-- categoria_id en tabla separada para evitar redundancia (ver contacto_categorias)
-- ============================================================
CREATE TABLE IF NOT EXISTS contactos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    nombre TEXT NOT NULL,
    apellido TEXT,
    email TEXT,
    telefono TEXT,
    telefono_alt TEXT,
    empresa TEXT,
    cargo TEXT,
    direccion TEXT,
    ciudad TEXT,
    notas TEXT,
    imagen_path TEXT,
    favorito INTEGER DEFAULT 0,           -- Mejora funcional: Favoritos
    fecha_cumpleanos DATE,               -- Para calendario de fechas especiales
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    eliminado INTEGER DEFAULT 0,          -- Papelera de reciclaje
    fecha_eliminacion DATETIME,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

-- ============================================================
-- TABLA: contacto_categorias (tabla de relación M:N)
-- Justificación 3FN: un contacto puede tener varias categorías
-- Evita dependencia transitiva si se pusiera categoria directamente en contactos
-- ============================================================
CREATE TABLE IF NOT EXISTS contacto_categorias (
    contacto_id INTEGER NOT NULL,
    categoria_id INTEGER NOT NULL,
    PRIMARY KEY (contacto_id, categoria_id),
    FOREIGN KEY (contacto_id) REFERENCES contactos(id) ON DELETE CASCADE,
    FOREIGN KEY (categoria_id) REFERENCES categorias(id)
);

-- ============================================================
-- TABLA: bitacora_auditoria (Mejora técnica obligatoria)
-- Justificación 3FN: cada campo depende directamente del id de registro
-- ============================================================
CREATE TABLE IF NOT EXISTS bitacora_auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER,
    accion TEXT NOT NULL,                 -- 'LOGIN', 'CREATE', 'UPDATE', 'DELETE', etc.
    tabla_afectada TEXT,
    registro_id INTEGER,
    detalle TEXT,
    ip_address TEXT,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

-- ============================================================
-- TABLA: correos_enviados
-- Registro de todos los correos enviados por los usuarios
-- ============================================================
CREATE TABLE IF NOT EXISTS correos_enviados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    remitente_id INTEGER NOT NULL,
    destinatario_email TEXT NOT NULL,
    destinatario_nombre TEXT,
    contacto_id INTEGER,
    asunto TEXT NOT NULL,
    cuerpo TEXT NOT NULL,
    tiene_adjunto INTEGER DEFAULT 0,
    nombre_adjunto TEXT,
    enviado_ok INTEGER DEFAULT 1,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (remitente_id) REFERENCES usuarios(id),
    FOREIGN KEY (contacto_id) REFERENCES contactos(id)
);

-- ============================================================
-- TABLA: etiquetas (Mejora funcional: Etiquetas)
-- ============================================================
CREATE TABLE IF NOT EXISTS etiquetas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    usuario_id INTEGER NOT NULL,
    color TEXT DEFAULT '#6c757d',
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

-- ============================================================
-- TABLA: contacto_etiquetas (relación M:N contactos-etiquetas)
-- ============================================================
CREATE TABLE IF NOT EXISTS contacto_etiquetas (
    contacto_id INTEGER NOT NULL,
    etiqueta_id INTEGER NOT NULL,
    PRIMARY KEY (contacto_id, etiqueta_id),
    FOREIGN KEY (contacto_id) REFERENCES contactos(id) ON DELETE CASCADE,
    FOREIGN KEY (etiqueta_id) REFERENCES etiquetas(id)
);

-- ============================================================
-- DATOS INICIALES
-- ============================================================

-- Roles del sistema
INSERT OR IGNORE INTO roles (id, nombre, descripcion) VALUES
    (1, 'administrador', 'Acceso total al sistema'),
    (2, 'usuario', 'Acceso estándar');

-- Preguntas secretas para recuperación de contraseña
INSERT OR IGNORE INTO preguntas_secretas (pregunta) VALUES
    ('¿Cuál es el nombre de tu primera mascota?'),
    ('¿En qué ciudad naciste?'),
    ('¿Cuál es el nombre de tu escuela primaria?'),
    ('¿Cuál es el apellido de soltera de tu madre?'),
    ('¿Cuál fue tu primer trabajo?'),
    ('¿Cuál es tu película favorita de la infancia?');

-- Categorías predefinidas
INSERT OR IGNORE INTO categorias (nombre, color, icono, es_predefinida) VALUES
    ('Trabajo', '#2563EB', '💼', 1),
    ('Familia', '#DC2626', '👨‍👩‍👧‍👦', 1),
    ('Amigos', '#16A34A', '😊', 1),
    ('Emergencias', '#EA580C', '🚨', 1),
    ('Médicos', '#7C3AED', '🏥', 1),
    ('Servicios', '#0891B2', '🔧', 1);

-- Usuario administrador por defecto (contraseña: Admin123!)
-- Hash generado con werkzeug pbkdf2:sha256
INSERT OR IGNORE INTO usuarios (username, email, password_hash, nombre_completo, rol_id, activo)
VALUES ('admin', 'admin@agenda.local',
        'pbkdf2:sha256:600000$rKJuqNam$placeholder_will_be_set_by_app',
        'Administrador del Sistema', 1, 1);
