"""
Setup script for ARGO AI System.

This script handles the installation and configuration of the ARGO AI System.
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ARGOSystemSetup:
    """Setup class for ARGO AI System."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.requirements_file = self.project_root / "requirements.txt"
        self.config_file = self.project_root / "config.env.example"
    
    def check_python_version(self):
        """Check if Python version is compatible."""
        logger.info("Checking Python version...")
        
        if sys.version_info < (3, 8):
            logger.error("Python 3.8 or higher is required")
            return False
        
        logger.info(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
        return True
    
    def install_dependencies(self):
        """Install Python dependencies."""
        logger.info("Installing Python dependencies...")
        
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "-r", str(self.requirements_file)
            ])
            logger.info("✅ Dependencies installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Error installing dependencies: {e}")
            return False
    
    def setup_directories(self):
        """Setup required directories."""
        logger.info("Setting up directories...")
        
        directories = [
            "data/raw",
            "data/processed",
            "data/exports",
            "data/vector_db",
            "data/chroma_db",
            "data/faiss_index",
            "logs"
        ]
        
        for directory in directories:
            dir_path = self.project_root / directory
            dir_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"✅ Created directory: {directory}")
        
        return True
    
    def create_config_file(self):
        """Create configuration file from example."""
        logger.info("Setting up configuration...")
        
        config_path = self.project_root / "config.env"
        
        if not config_path.exists():
            if self.config_file.exists():
                import shutil
                shutil.copy(self.config_file, config_path)
                logger.info("✅ Configuration file created from example")
                logger.info("⚠️ Please edit config.env with your actual configuration values")
            else:
                logger.warning("⚠️ Configuration example file not found")
        else:
            logger.info("✅ Configuration file already exists")
        
        return True
    
    def check_postgresql(self):
        """Check if PostgreSQL is available."""
        logger.info("Checking PostgreSQL availability...")
        
        try:
            import psycopg2
            logger.info("✅ psycopg2 module available")
            
            # Try to connect to default PostgreSQL
            try:
                conn = psycopg2.connect(
                    host="localhost",
                    port="5432",
                    database="postgres",
                    user="postgres",
                    password="password"
                )
                conn.close()
                logger.info("✅ PostgreSQL connection successful")
                return True
            except psycopg2.OperationalError:
                logger.warning("⚠️ PostgreSQL not accessible with default credentials")
                logger.info("Please ensure PostgreSQL is running and update config.env with correct credentials")
                return False
                
        except ImportError:
            logger.error("❌ psycopg2 module not available")
            return False
    
    def check_openai_api(self):
        """Check if OpenAI API key is configured."""
        logger.info("Checking OpenAI API configuration...")
        
        api_key = os.getenv('OPENAI_API_KEY')
        if api_key:
            logger.info("✅ OpenAI API key found in environment")
            return True
        else:
            logger.warning("⚠️ OpenAI API key not found in environment")
            logger.info("Please set OPENAI_API_KEY environment variable or add it to config.env")
            return False
    
    def run_tests(self):
        """Run basic tests to verify installation."""
        logger.info("Running basic tests...")
        
        try:
            # Test imports
            sys.path.append(str(self.project_root / "src"))
            
            from database.models import DatabaseManager
            from database.vector_db import ARGOVectorDatabase
            from rag.llm_interface import ARGOLLMInterface
            from utils.data_export import DataExporter
            
            logger.info("✅ All modules imported successfully")
            return True
            
        except ImportError as e:
            logger.error(f"❌ Import error: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Test error: {e}")
            return False
    
    def print_next_steps(self):
        """Print next steps for the user."""
        logger.info("\n" + "=" * 60)
        logger.info("🎯 NEXT STEPS")
        logger.info("=" * 60)
        
        print("""
1. Configure your environment:
   - Edit config.env with your database credentials
   - Set OPENAI_API_KEY environment variable (optional for demo)

2. Setup PostgreSQL database:
   - Install PostgreSQL if not already installed
   - Create a database named 'argo_data'
   - Update config.env with your database credentials

3. Run the demo:
   python demo.py

4. Start the Streamlit dashboard:
   streamlit run src/dashboard/main.py

5. Access the system:
   - Open your browser to http://localhost:8501
   - Use the chat interface to ask questions about ARGO data

For more information, see README.md
        """)
    
    def run_setup(self):
        """Run the complete setup process."""
        logger.info("🚀 Starting ARGO AI System Setup")
        logger.info("=" * 60)
        
        setup_steps = [
            ("Python Version Check", self.check_python_version),
            ("Directory Setup", self.setup_directories),
            ("Dependency Installation", self.install_dependencies),
            ("Configuration Setup", self.create_config_file),
            ("PostgreSQL Check", self.check_postgresql),
            ("OpenAI API Check", self.check_openai_api),
            ("Basic Tests", self.run_tests)
        ]
        
        results = []
        
        for step_name, step_func in setup_steps:
            logger.info(f"\n🔄 Running: {step_name}")
            try:
                success = step_func()
                results.append((step_name, success))
            except Exception as e:
                logger.error(f"❌ {step_name} failed with exception: {e}")
                results.append((step_name, False))
        
        # Summary
        logger.info("\n" + "=" * 60)
        logger.info("📊 SETUP SUMMARY")
        logger.info("=" * 60)
        
        successful_steps = sum(1 for _, success in results if success)
        total_steps = len(results)
        
        for step_name, success in results:
            status = "✅ PASS" if success else "❌ FAIL"
            logger.info(f"{status} {step_name}")
        
        logger.info(f"\n🎯 Overall: {successful_steps}/{total_steps} steps completed successfully")
        
        if successful_steps >= 5:  # Allow some flexibility
            logger.info("🎉 Setup completed successfully!")
            self.print_next_steps()
            return True
        else:
            logger.error("❌ Setup failed. Please check the errors above and try again.")
            return False


def main():
    """Main function to run setup."""
    setup = ARGOSystemSetup()
    success = setup.run_setup()
    
    if success:
        print("\n🎉 ARGO AI System setup completed successfully!")
    else:
        print("\n❌ Setup failed. Please check the logs above and try again.")
        sys.exit(1)


if __name__ == "__main__":
    main()
