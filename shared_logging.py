"""
Shared logging configuration for all Python services
"""
import logging
import os
from pathlib import Path
from loguru import logger
import sys

def setup_service_logging(service_name: str, log_level: str = "INFO"):
    """
    Setup logging configuration for a specific service
    
    Args:
        service_name: Name of the service (e.g., 'auth-service')
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Validate and sanitize log level
    valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    if not log_level or log_level.strip() == "" or log_level.upper() not in valid_levels:
        log_level = "INFO"  # Default to INFO if invalid or empty
    else:
        log_level = log_level.upper()
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs") / service_name
    logs_dir.mkdir(parents=True, exist_ok=True)
    
    # Remove default loguru handler
    logger.remove()
    
    # Console handler with service identification
    console_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>[{extra[service_name]}]</cyan> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )
    
    logger.add(
        sys.stdout,
        format=console_format,
        level=log_level,
        colorize=True,
        backtrace=True,
        diagnose=True
    )
    
    # Main log file
    main_log_file = logs_dir / f"{service_name}.log"
    logger.add(
        main_log_file,
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | [{extra[service_name]}] | {name}:{function}:{line} - {message}",
        level=log_level,
        rotation="50 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True
    )
    
    # Error log file
    error_log_file = logs_dir / f"{service_name}-error.log"
    logger.add(
        error_log_file,
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | [{extra[service_name]}] | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="50 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True
    )
    
    # Debug log file (only in development)
    if log_level == "DEBUG":
        debug_log_file = logs_dir / f"{service_name}-debug.log"
        logger.add(
            debug_log_file,
            format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | [{extra[service_name]}] | {name}:{function}:{line} - {message}",
            level="DEBUG",
            rotation="50 MB",
            retention="7 days",
            compression="zip",
            backtrace=True,
            diagnose=True
        )
    
    # Bind service_name to logger for the startup messages
    bound_logger = logger.bind(service_name=service_name.upper().replace('-', '-'))
    
    # Log service startup
    bound_logger.info(f"🚀 {service_name.upper().replace('-', ' ')} SERVICE STARTING")
    bound_logger.info(f"📁 Log files location: {logs_dir.absolute()}")
    bound_logger.info(f"📊 Log level: {log_level}")
    
    return logger

def get_service_logger(service_name: str):
    """
    Get a logger instance for a specific service
    """
    return logger.bind(service_name=service_name.upper().replace('-', '-'))