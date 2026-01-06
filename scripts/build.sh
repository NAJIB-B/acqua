#!/bin/bash
set -e
trap 'echo "Error occurred at line $LINENO. Exiting."; exit 1' ERR

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Build configuration
BUILD_ENVIRONMENT=""
ENABLE_TOKEN_REPLACEMENT=false
VERBOSE=false

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--environment)
            BUILD_ENVIRONMENT="$2"
            ENABLE_TOKEN_REPLACEMENT=true
            shift 2
            ;;
        -t|--token-replacement)
            ENABLE_TOKEN_REPLACEMENT=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  -e, --environment ENV    Build for specific environment (dev, qa, prod)"
            echo "  -t, --token-replacement  Enable token replacement"
            echo "  -v, --verbose           Verbose output"
            echo "  -h, --help              Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0 -e dev               # Build for dev environment with token replacement"
            echo "  $0 -t                   # Build with token replacement (auto-detect environment)"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

echo -e "${BLUE}Building Credtheon Authentication Service...${NC}"

# Check if we're in the project root
if [ ! -f "requirements.txt" ]; then
    echo -e "${RED}Error: requirements.txt not found. Please run this script from the project root directory.${NC}"
    exit 1
fi

# Check Python version (recommend 3.8+)
PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Python version: $PYTHON_VERSION"

# Validate Python version
if python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)"; then
    echo "Python version is compatible (3.8+)"
else
    echo "Warning: Python version may be too old. Recommended: 3.8+"
fi

# Remove existing virtual environment to ensure clean build
if [ -d "venv" ]; then
    echo "Removing existing virtual environment for clean build..."
    rm -rf venv
fi

# Create and activate a virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

source venv/bin/activate

echo "Installing dependencies..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt > /dev/null 2>&1

# Fix fastapi-mail SecretStr import issue (compatibility with Pydantic v2)
echo "Applying fastapi-mail compatibility patch..."
# Find the fastapi_mail package directory
SITE_PACKAGES=$(python -c "import site; print(site.getsitepackages()[0])" 2>/dev/null)
if [ -n "$SITE_PACKAGES" ]; then
    FASTAPI_MAIL_CONFIG="$SITE_PACKAGES/fastapi_mail/config.py"
    if [ -f "$FASTAPI_MAIL_CONFIG" ]; then
        # Check if SecretStr is already imported
        if ! grep -q "from pydantic import.*SecretStr" "$FASTAPI_MAIL_CONFIG"; then
            # Add SecretStr to the pydantic import line
            sed -i.bak 's/from pydantic import \(.*\)/from pydantic import \1, SecretStr/' "$FASTAPI_MAIL_CONFIG"
            echo "  ✓ Applied fastapi-mail SecretStr import patch"
        else
            echo "  ✓ fastapi-mail patch already applied"
        fi
    else
        echo "  ⚠ fastapi-mail config.py not found (package may not be installed)"
    fi
else
    echo "  ⚠ Could not determine site-packages location"
fi

echo "✅ Build completed - FastAPI $(python -c "import fastapi; print(fastapi.__version__)")"

# Function to find token utility JAR
find_token_utility_jar() {
    local custom_path="$1"
    
    # If custom path is provided, use it
    if [ -n "$custom_path" ] && [ -f "$custom_path" ]; then
        echo "$custom_path"
        return 0
    fi
    
    # Search in common locations
    local search_paths=(
        "../../token-utility/target/token-utility-*.jar"
        "../../../token-utility/target/token-utility-*.jar"
        "../../token-utility/deploy/*/token-utility/token-utility-*.jar"
    )
    
    for path_pattern in "${search_paths[@]}"; do
        for jar_file in $path_pattern; do
            if [ -f "$jar_file" ]; then
                echo "$jar_file"
                return 0
            fi
        done
    done
    
    return 1
}

# Function to perform token replacement
perform_token_replacement() {
    if [ "$ENABLE_TOKEN_REPLACEMENT" = true ]; then
        echo ""
        echo -e "${BLUE}=============================================================================${NC}"
        echo -e "${BLUE}  TOKEN REPLACEMENT${NC}"
        echo -e "${BLUE}=============================================================================${NC}"
        
        # Check if .env.ini template exists
        local template_file=".env.ini"
        if [ ! -f "$template_file" ]; then
            echo -e "${YELLOW}[WARNING]${NC} No .env.ini template found, skipping token replacement"
            return 0
        fi
        
        # Determine environment if not specified
        if [ -z "$BUILD_ENVIRONMENT" ]; then
            if [ -f "../properties/dev.application.properties" ]; then
                BUILD_ENVIRONMENT="dev"
                echo -e "${BLUE}[INFO]${NC} Auto-detected environment: $BUILD_ENVIRONMENT"
            else
                echo -e "${YELLOW}[WARNING]${NC} No environment specified and dev.application.properties not found"
                return 0
            fi
        fi
        
        # Check if properties file exists
        local properties_file="../properties/${BUILD_ENVIRONMENT}.application.properties"
        if [ ! -f "$properties_file" ]; then
            echo -e "${RED}[ERROR]${NC} Properties file not found: $properties_file"
            echo -e "${YELLOW}[INFO]${NC} Available properties files:"
            ls -1 ../properties/*.properties 2>/dev/null | sed 's/.*\///' | sed 's/\.application\.properties$//' | sed 's/^/  - /' || echo "  No properties files found"
            return 1
        fi
        
        # Find token utility JAR
        local token_jar
        if ! token_jar=$(find_token_utility_jar ""); then
            echo -e "${RED}[ERROR]${NC} Token utility JAR not found"
            echo -e "${YELLOW}[INFO]${NC} Please build the token utility first:"
            echo -e "${YELLOW}[INFO]${NC}   cd ../../token-utility && ./scripts/build.sh"
            return 1
        fi
        
        echo -e "${BLUE}[INFO]${NC} Performing token replacement for environment: $BUILD_ENVIRONMENT"
        echo -e "${BLUE}[INFO]${NC} Template: $template_file"
        echo -e "${BLUE}[INFO]${NC} Output: .env"
        echo -e "${BLUE}[INFO]${NC} Properties: $properties_file"
        echo -e "${BLUE}[INFO]${NC} Token utility: $token_jar"
        
        # Backup existing .env if it exists
        if [ -f ".env" ]; then
            cp ".env" ".env.backup"
            echo -e "${BLUE}[INFO]${NC} Backed up existing .env to .env.backup"
        fi
        
        # Run token replacement
        if java -jar "$token_jar" "$BUILD_ENVIRONMENT" "$template_file" ".env" "$properties_file"; then
            echo -e "${GREEN}[SUCCESS]${NC} Token replacement completed successfully"
            
            # Show some statistics
            if [ -f ".env" ]; then
                local env_lines=$(wc -l < ".env")
                local token_count=$(grep -c "=" ".env" 2>/dev/null || echo "0")
                echo -e "${BLUE}[INFO]${NC} Generated .env with $env_lines lines and $token_count environment variables"
            fi
        else
            echo -e "${RED}[ERROR]${NC} Token replacement failed"
            
            # Restore backup if replacement failed
            if [ -f ".env.backup" ]; then
                mv ".env.backup" ".env"
                echo -e "${BLUE}[INFO]${NC} Restored original .env from backup"
            fi
            return 1
        fi
        
        echo ""
    fi
}

# Perform token replacement if enabled
perform_token_replacement

echo -e "${GREEN}Build completed successfully!${NC}"
echo -e "${BLUE}You can now run the application using: ./scripts/start.sh${NC}"

# Show usage information if token replacement was performed
if [ "$ENABLE_TOKEN_REPLACEMENT" = true ] && [ -f ".env" ]; then
    echo ""
    echo -e "${BLUE}=============================================================================${NC}"
    echo -e "${BLUE}  ENVIRONMENT CONFIGURATION${NC}"
    echo -e "${BLUE}=============================================================================${NC}"
    echo -e "${GREEN}✓ Environment file (.env) has been generated${NC}"
    echo -e "${BLUE}[INFO]${NC} The application will load environment variables from .env file"
    echo -e "${BLUE}[INFO]${NC} To rebuild with a different environment, use: ./scripts/build.sh -e <environment>"
fi 