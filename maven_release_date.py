"""
Maven Release Date Fetcher

A standalone module for fetching Maven component release dates.
Can be integrated into any project by importing get_maven_release_date function.

Usage:
    from maven_release_date import get_maven_release_date
    
    release_date = get_maven_release_date(
        "https://repo1.maven.org/maven2/org/apache/logging/log4j/log4j-core",
        "2.25.0"
    )
"""

import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import urlparse, urljoin
import re
import logging
from typing import Optional, Dict, Any
from bs4 import BeautifulSoup

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


def get_maven_release_date(maven_url: str, version: str) -> Optional[str]:
    try:
        logger.info(f"Fetching release date for {_extract_artifact_info(maven_url)} version {version}")
        
        directory_date = _try_directory_listing(maven_url, version)
        if directory_date:
            logger.info(f"Found date via directory listing: {directory_date}")
            return directory_date
            
        logger.warning(f"Could not find release date for {_extract_artifact_info(maven_url)} version {version}")
        return None
        
    except Exception as e:
        logger.error(f"Error fetching release date: {str(e)}")
        return None


def _extract_artifact_info(maven_url: str) -> str:
    try:
        # Extract group:artifact from URL path
        path = urlparse(maven_url).path
        # Remove /maven2/ prefix and split by /
        parts = path.replace('/maven2/', '').split('/')
        if len(parts) >= 2:
            # Last part is usually artifact name, before that is group parts
            artifact = parts[-1]
            group = '.'.join(parts[:-1])
            return f"{group}:{artifact}"
        return maven_url
    except:
        return maven_url


def _try_directory_listing(maven_url: str, version: str) -> Optional[str]:
    try:
        # Extract artifact ID from URL for POM filename matching
        parsed = urlparse(maven_url)
        path_parts = [p for p in parsed.path.split('/') if p]
        
        if 'maven2' in path_parts:
            maven2_idx = path_parts.index('maven2')
            path_parts = path_parts[maven2_idx + 1:]
        
        if not path_parts:
            return None
            
        artifact_id = path_parts[-1]
        pom_filename = f"{artifact_id}-{version}.pom"
        
        # Construct version directory URL
        version_url = urljoin(maven_url + '/', f"{version}/")
        
        # Use Session for better connection handling
        session = requests.Session()
        
        # Use comprehensive browser headers (but exclude Accept-Encoding to prevent Brotli issues)
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
        response = session.get(version_url, timeout=10, headers=headers)
        response.raise_for_status()
        
        # Parse HTML DOM structure using BeautifulSoup with lxml parser (more accurate)
        # Fallback to html.parser if lxml is not installed
        try:
            soup = BeautifulSoup(response.text, 'lxml')
        except:
            soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find the <pre id="contents"> element that contains the directory listing
        contents_pre = soup.find('pre', id='contents')
        
        if contents_pre:
            # Get the text content from the pre element (this is what the browser renders)
            listing_text = contents_pre.get_text()
            
            # Look for the line containing the POM file
            for line in listing_text.split('\n'):
                if pom_filename in line:
                    
                    # Extract date from line: "filename.pom                     YYYY-MM-DD HH:MM      SIZE"
                    date_patterns = [
                        r'(\d{4}-\d{2}-\d{2})\s+\d{2}:\d{2}',  # YYYY-MM-DD HH:MM
                        r'(\d{2}-\w{3}-\d{4})\s+\d{2}:\d{2}',  # DD-MMM-YYYY HH:MM
                        r'(\d{4}/\d{2}/\d{2})',                 # YYYY/MM/DD
                    ]
                    
                    for pattern in date_patterns:
                        match = re.search(pattern, line)
                        if match:
                            date_str = match.group(1)
                            try:
                                if '-' in date_str and len(date_str.split('-')[0]) == 4:
                                    # YYYY-MM-DD format
                                    return date_str
                                elif '-' in date_str and len(date_str.split('-')[2]) == 4:
                                    # DD-MMM-YYYY format
                                    date_obj = datetime.strptime(date_str, '%d-%b-%Y')
                                    formatted_date = date_obj.strftime('%Y-%m-%d')
                                    return formatted_date
                                elif '/' in date_str:
                                    # YYYY/MM/DD format
                                    date_obj = datetime.strptime(date_str, '%Y/%m/%d')
                                    formatted_date = date_obj.strftime('%Y-%m-%d')
                                    return formatted_date
                            except ValueError:
                                continue
        return None
        
    except Exception as e:
        logger.debug(f"Directory listing parsing failed: {str(e)}")
        return None


if __name__ == "__main__":
    # Example usage
    test_url = "https://repo1.maven.org/maven2/org/apache/logging/log4j/log4j-core"
    test_version = "2.25.0"
    
    release_date = get_maven_release_date(test_url, test_version)
    if release_date:
        print(f"Release date for log4j-core {test_version}: {release_date}")
    else:
        print(f"Could not find release date for log4j-core {test_version}")