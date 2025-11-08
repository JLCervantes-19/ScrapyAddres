#!/bin/bash
# Script helper para ejecutar ScrapyAddres con Docker

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Función para imprimir mensajes
print_info() {
    echo -e "${BLUE}ℹ ${NC}$1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Banner
echo -e "${BLUE}"
cat << "EOF"
╔═══════════════════════════════════════╗
║     ScrapyAddres - Docker Runner     ║
║   Consultas ADRES automatizadas      ║
╚═══════════════════════════════════════╝
EOF
echo -e "${NC}"

# Verificar que Docker esté instalado
if ! command -v docker &> /dev/null; then
    print_error "Docker no está instalado. Instálalo desde https://www.docker.com/"
    exit 1
fi

# Verificar que Docker esté corriendo
if ! docker info &> /dev/null; then
    print_error "Docker no está corriendo. Inícialo y vuelve a intentar."
    exit 1
fi

print_success "Docker está instalado y corriendo"

# Verificar si existe .env
if [ ! -f .env ]; then
    print_warning "Archivo .env no encontrado"
    print_info "Creando .env desde .env.example..."
    cp .env.example .env
    print_success ".env creado"
    print_warning "Edita .env para agregar tu ANTICAPTCHA_API_KEY (opcional)"
fi

# Función para mostrar menú
show_menu() {
    echo ""
    echo -e "${GREEN}Opciones disponibles:${NC}"
    echo "  1) Ejecutar consulta (interactivo)"
    echo "  2) Construir/reconstruir imagen"
    echo "  3) Ver logs"
    echo "  4) Limpiar contenedores y volúmenes"
    echo "  5) Ejecutar bash dentro del contenedor"
    echo "  6) Iniciar servidor VNC (debugging)"
    echo "  7) Ver estado de contenedores"
    echo "  8) Salir"
    echo ""
}

# Función para ejecutar consulta
run_query() {
    print_info "Ejecutando consulta ADRES..."
    docker-compose run --rm scrapy-adres
}

# Función para construir imagen
build_image() {
    print_info "Construyendo imagen Docker..."
    docker-compose build
    print_success "Imagen construida exitosamente"
}

# Función para ver logs
view_logs() {
    print_info "Mostrando logs (Ctrl+C para salir)..."
    docker-compose logs -f scrapy-adres
}

# Función para limpiar
cleanup() {
    print_warning "Esto eliminará todos los contenedores y volúmenes"
    read -p "¿Estás seguro? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Limpiando..."
        docker-compose down -v
        print_success "Limpieza completada"
    else
        print_info "Operación cancelada"
    fi
}

# Función para ejecutar bash
run_bash() {
    print_info "Iniciando shell en el contenedor..."
    docker-compose run --rm scrapy-adres /bin/bash
}

# Función para iniciar VNC
start_vnc() {
    print_info "Iniciando servidor VNC..."
    print_info "Conéctate con un cliente VNC a localhost:5900"
    docker-compose --profile debug up vnc-server
}

# Función para ver estado
show_status() {
    print_info "Estado de contenedores Docker:"
    docker-compose ps
}

# Menú interactivo
while true; do
    show_menu
    read -p "Selecciona una opción (1-8): " choice

    case $choice in
        1)
            run_query
            ;;
        2)
            build_image
            ;;
        3)
            view_logs
            ;;
        4)
            cleanup
            ;;
        5)
            run_bash
            ;;
        6)
            start_vnc
            ;;
        7)
            show_status
            ;;
        8)
            print_success "¡Hasta luego!"
            exit 0
            ;;
        *)
            print_error "Opción inválida. Intenta de nuevo."
            ;;
    esac

    # Pausa antes de volver al menú
    echo ""
    read -p "Presiona Enter para continuar..."
done
