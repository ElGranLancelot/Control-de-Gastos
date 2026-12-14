-- =====================================================================
-- Sistema Web de Control de Gastos Personales
-- Desarrollador: Camilo Garay | SENA - Tecnología en ADSO
-- Motor: MySQL 8.0+
-- Versión 2: las categorías pertenecen a cada usuario
-- =====================================================================

DROP DATABASE IF EXISTS control_gastos;
CREATE DATABASE control_gastos
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE control_gastos;

-- ---------------------------------------------------------------------
-- 1. USUARIO
-- ---------------------------------------------------------------------
CREATE TABLE usuario (
    id_usuario     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nombre         VARCHAR(80)  NOT NULL,
    apellido       VARCHAR(80)  NOT NULL,
    correo         VARCHAR(120) NOT NULL,
    contrasena     VARCHAR(255) NOT NULL COMMENT 'Hash de la contraseña, nunca texto plano',
    fecha_registro DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_usuario_correo UNIQUE (correo)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. CATEGORIA (pertenece a un usuario)
-- ---------------------------------------------------------------------
CREATE TABLE categoria (
    id_categoria INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_usuario   INT UNSIGNED NOT NULL,
    nombre       VARCHAR(60)  NOT NULL,
    descripcion  VARCHAR(255) NULL,
    tipo         ENUM('gasto', 'ingreso', 'ambos') NOT NULL DEFAULT 'gasto',
    CONSTRAINT uq_categoria_usuario_nombre UNIQUE (id_usuario, nombre),
    CONSTRAINT fk_categoria_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. INGRESO (la categoría es opcional)
-- ---------------------------------------------------------------------
CREATE TABLE ingreso (
    id_ingreso   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_usuario   INT UNSIGNED  NOT NULL,
    id_categoria INT UNSIGNED  NULL,
    valor        DECIMAL(12,2) NOT NULL,
    fecha        DATE          NOT NULL,
    descripcion  VARCHAR(255)  NULL,
    CONSTRAINT chk_ingreso_valor CHECK (valor > 0),
    CONSTRAINT fk_ingreso_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_ingreso_categoria
        FOREIGN KEY (id_categoria) REFERENCES categoria (id_categoria)
        ON DELETE SET NULL ON UPDATE CASCADE,
    INDEX idx_ingreso_usuario_fecha (id_usuario, fecha),
    INDEX idx_ingreso_categoria (id_categoria)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 4. GASTO (la categoría es obligatoria)
-- NOTA: borrar un usuario directamente por SQL puede chocar con el
-- RESTRICT de id_categoria; elimina primero sus gastos, o hazlo desde
-- el ORM, que respeta el orden de borrado.
-- ---------------------------------------------------------------------
CREATE TABLE gasto (
    id_gasto     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_usuario   INT UNSIGNED  NOT NULL,
    id_categoria INT UNSIGNED  NOT NULL,
    valor        DECIMAL(12,2) NOT NULL,
    fecha        DATE          NOT NULL,
    descripcion  VARCHAR(255)  NULL,
    CONSTRAINT chk_gasto_valor CHECK (valor > 0),
    CONSTRAINT fk_gasto_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_gasto_categoria
        FOREIGN KEY (id_categoria) REFERENCES categoria (id_categoria)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    INDEX idx_gasto_usuario_fecha (id_usuario, fecha),
    INDEX idx_gasto_categoria (id_categoria)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. REPORTE
-- ---------------------------------------------------------------------
CREATE TABLE reporte (
    id_reporte INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT UNSIGNED NOT NULL,
    fecha      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    tipo       ENUM('periodo', 'categoria') NOT NULL,
    CONSTRAINT fk_reporte_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_reporte_usuario (id_usuario)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- VISTA: Saldo disponible por usuario (RF09)
-- SALDO DISPONIBLE = TOTAL INGRESOS - TOTAL GASTOS
-- ---------------------------------------------------------------------
CREATE VIEW v_saldo_usuario AS
SELECT
    u.id_usuario,
    COALESCE(i.total_ingresos, 0)                               AS total_ingresos,
    COALESCE(g.total_gastos, 0)                                 AS total_gastos,
    COALESCE(i.total_ingresos, 0) - COALESCE(g.total_gastos, 0) AS saldo_disponible
FROM usuario u
LEFT JOIN (SELECT id_usuario, SUM(valor) AS total_ingresos FROM ingreso GROUP BY id_usuario) i
       ON i.id_usuario = u.id_usuario
LEFT JOIN (SELECT id_usuario, SUM(valor) AS total_gastos   FROM gasto   GROUP BY id_usuario) g
       ON g.id_usuario = u.id_usuario;
-- ---------------------------------------------------------------------
-- 6. META
-- ---------------------------------------------------------------------
CREATE TABLE meta (
    id_meta         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_usuario      INT UNSIGNED  NOT NULL,
    nombre          VARCHAR(100)  NOT NULL,
    valor_objetivo  DECIMAL(14,2) NOT NULL,
    frecuencia      ENUM('diaria','semanal','mensual') NOT NULL,
    valor_cuota     DECIMAL(12,2) NOT NULL,
    fecha_inicio    DATE          NOT NULL,
    fecha_creacion  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_meta_objetivo CHECK (valor_objetivo > 0),
    CONSTRAINT chk_meta_cuota CHECK (valor_cuota > 0),
    CONSTRAINT fk_meta_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_meta_usuario (id_usuario)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 7. APORTE
-- ---------------------------------------------------------------------
CREATE TABLE aporte (
    id_aporte       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_meta         INT UNSIGNED  NOT NULL,
    id_gasto        INT UNSIGNED  NULL,
    valor           DECIMAL(12,2) NOT NULL,
    fecha           DATE          NOT NULL,
    descripcion     VARCHAR(255)  NULL,
    nota            VARCHAR(255)  NULL,
    CONSTRAINT chk_aporte_valor CHECK (valor > 0),
    CONSTRAINT fk_aporte_meta
        FOREIGN KEY (id_meta) REFERENCES meta (id_meta)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_aporte_gasto
        FOREIGN KEY (id_gasto) REFERENCES gasto (id_gasto)
        ON DELETE SET NULL ON UPDATE CASCADE,
    INDEX idx_aporte_meta (id_meta)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 8. PRESUPUESTO
-- ---------------------------------------------------------------------
CREATE TABLE presupuesto (
    id_presupuesto INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_usuario     INT UNSIGNED  NOT NULL,
    id_categoria   INT UNSIGNED  NOT NULL,
    limite_mensual DECIMAL(12,2) NOT NULL,
    CONSTRAINT uq_presupuesto_usuario_categoria UNIQUE (id_usuario, id_categoria),
    CONSTRAINT chk_presupuesto_limite CHECK (limite_mensual > 0),
    CONSTRAINT fk_presupuesto_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_presupuesto_categoria
        FOREIGN KEY (id_categoria) REFERENCES categoria (id_categoria)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 9. RECURRENTE
-- ---------------------------------------------------------------------
CREATE TABLE recurrente (
    id_recurrente INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_usuario    INT UNSIGNED  NOT NULL,
    tipo          ENUM('ingreso', 'gasto') NOT NULL,
    id_categoria  INT UNSIGNED  NULL,
    valor         DECIMAL(12,2) NOT NULL,
    frecuencia    ENUM('semanal', 'quincenal', 'mensual') NOT NULL,
    proxima_fecha DATE          NOT NULL,
    descripcion   VARCHAR(255)  NOT NULL,
    activo        TINYINT(1)    NOT NULL DEFAULT 1,
    CONSTRAINT chk_recurrente_valor CHECK (valor > 0),
    CONSTRAINT fk_recurrente_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_recurrente_categoria
        FOREIGN KEY (id_categoria) REFERENCES categoria (id_categoria)
        ON DELETE SET NULL ON UPDATE CASCADE,
    INDEX idx_recurrente_usuario_fecha (id_usuario, proxima_fecha)
) ENGINE=InnoDB;
