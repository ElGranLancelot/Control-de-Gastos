-- =====================================================================
-- seed.sql (OPCIONAL) - Categorías predeterminadas para un usuario
-- Ejecutar DESPUÉS de schema.sql
-- =====================================================================

USE control_gastos;

DROP PROCEDURE IF EXISTS sp_crear_categorias_predeterminadas;

DELIMITER //

CREATE PROCEDURE sp_crear_categorias_predeterminadas(IN p_id_usuario INT UNSIGNED)
BEGIN
    -- INSERT IGNORE evita duplicados gracias a UNIQUE (id_usuario, nombre)
    INSERT IGNORE INTO categoria (id_usuario, nombre, descripcion, tipo) VALUES
        (p_id_usuario, 'Salario',         'Ingresos por trabajo o contrato',     'ingreso'),
        (p_id_usuario, 'Otros ingresos',  'Ingresos ocasionales o extra',        'ingreso'),
        (p_id_usuario, 'Alimentación',    'Mercado, restaurantes y domicilios',  'gasto'),
        (p_id_usuario, 'Transporte',      'Bus, taxi, gasolina, mantenimiento',  'gasto'),
        (p_id_usuario, 'Vivienda',        'Arriendo, servicios públicos, internet', 'gasto'),
        (p_id_usuario, 'Salud',           'Medicinas, citas médicas, seguros',   'gasto'),
        (p_id_usuario, 'Educación',       'Matrículas, libros, cursos',          'gasto'),
        (p_id_usuario, 'Entretenimiento', 'Salidas, suscripciones, ocio',        'gasto'),
        (p_id_usuario, 'Otros gastos',    'Gastos no clasificados',              'gasto');
END //

DELIMITER ;

-- Ejemplo de uso para el usuario con id 1:
-- CALL sp_crear_categorias_predeterminadas(1);

-- NOTA: la aplicación Flask hace lo mismo al registrar un usuario
-- con Categoria.crear_predeterminadas(usuario) (ver app/models/categoria.py).
