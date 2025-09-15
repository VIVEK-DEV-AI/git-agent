import os
import requests
import zipfile
import argparse
from pathlib import Path

class SimpleGitHubAgent:
    def __init__(self, download_dir="projects"):
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)
        print(f"GitHub Agent initialized. Files will be saved to {self.download_dir}")
    
    def process_query(self, query):
        """Process a natural language query and determine the appropriate action"""
        query = query.lower()
        
        # Check what the user wants to do
        if any(word in query for word in ["download", "get", "fetch"]) and ("github" in query or "http" in query):
            # Extract GitHub URL
            words = query.split()
            for word in words:
                if "github.com" in word or word.startswith("http"):
                    return self.download_repo(word)
            return "I couldn't find a GitHub URL in your request. Please include the full URL."
            
        elif any(word in query for word in ["list", "show"]) and any(word in query for word in ["repo", "download", "project"]):
            return self.list_repos()
            
        elif any(word in query for word in ["analyze", "structure", "files"]):
            # Try to find repo name after common phrases
            words = query.split()
            for i, word in enumerate(words):
                if i < len(words) - 1:
                    if word in ["repo", "repository", "project", "for", "of"]:
                        possible_repo = words[i+1].strip(".,;:")
                        if self.repo_exists(possible_repo):
                            return self.analyze_repo(possible_repo)
            
            # If we couldn't identify the repo, list available ones
            return "Which repository would you like to analyze? Available repos:\n" + self.list_repos()
            
        else:
            return "I can:\n- Download a GitHub repository (provide a URL)\n- List downloaded repositories\n- Analyze a repository's structure"
    
    def download_repo(self, url):
        """Download a GitHub repository from URL"""
        try:
            # Clean up and validate URL
            url = url.strip()
            if url.endswith('/'):
                url = url[:-1]
                
            # Extract repo owner and name
            parts = url.split('/')
            if len(parts) < 5 or "github.com" not in url:
                return f"Invalid GitHub URL: {url}"
                
            owner = parts[-2]
            repo_name = parts[-1]
            
            # Create directory for the repo
            repo_dir = self.download_dir / repo_name
            repo_dir.mkdir(exist_ok=True)
            zip_path = repo_dir / f"{repo_name}.zip"
            
            # Try main branch first, then master
            branches = ["main", "master"]
            success = False
            
            for branch in branches:
                download_url = f"https://github.com/{owner}/{repo_name}/archive/refs/heads/{branch}.zip"
                print(f"Trying to download from {branch} branch...")
                
                response = requests.get(download_url)
                if response.status_code == 200:
                    # Save the ZIP file
                    with open(zip_path, 'wb') as f:
                        f.write(response.content)
                    
                    # Extract the ZIP file
                    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                        zip_ref.extractall(repo_dir)
                    
                    success = True
                    break
            
            if not success:
                return f"Could not download the repository. Make sure the URL is correct and the repository is public."
                
            return f"✅ Successfully downloaded {repo_name} repository!"
            
        except Exception as e:
            return f"Error downloading repository: {str(e)}"
    
    def list_repos(self):
        """List all downloaded repositories"""
        repos = [d.name for d in self.download_dir.iterdir() if d.is_dir()]
        if not repos:
            return "No repositories downloaded yet."
        return "Downloaded repositories:\n- " + "\n- ".join(repos)
    
    def repo_exists(self, repo_name):
        """Check if a repository exists in the download directory"""
        return (self.download_dir / repo_name).exists()
    
    def analyze_repo(self, repo_name):
        """Provide a simple analysis of repository structure"""
        try:
            repo_dir = self.download_dir / repo_name
            if not repo_dir.exists():
                return f"Repository '{repo_name}' not found."
            
            # Find the actual extracted directory (which may include branch name)
            extracted_dirs = list(repo_dir.glob(f"{repo_name}-*"))
            if extracted_dirs:
                actual_dir = extracted_dirs[0]
            else:
                actual_dir = repo_dir
            
            # Count files by type
            file_types = {}
            total_files = 0
            total_dirs = 0
            
            for root, dirs, files in os.walk(actual_dir):
                total_dirs += len(dirs)
                total_files += len(files)
                
                for file in files:
                    ext = os.path.splitext(file)[1].lower()
                    if ext:
                        file_types[ext] = file_types.get(ext, 0) + 1
            
            # Get main directories at the root level
            root_dirs = [d.name for d in actual_dir.iterdir() if d.is_dir()]
            
            # Prepare report
            report = f"📂 Repository: {repo_name}\n"
            report += f"📊 Stats: {total_files} files, {total_dirs} directories\n\n"
            
            if file_types:
                report += "📋 File types:\n"
                for ext, count in sorted(file_types.items(), key=lambda x: x[1], reverse=True)[:5]:
                    report += f"- {ext}: {count} files\n"
            
            if root_dirs:
                report += "\n🔍 Main directories:\n- " + "\n- ".join(root_dirs[:10])
                if len(root_dirs) > 10:
                    report += "\n- ..."
            
            return report
            
        except Exception as e:
            return f"Error analyzing repository: {str(e)}"

def main():
    parser = argparse.ArgumentParser(description="Simple GitHub Repository Agent")
    parser.add_argument("--dir", default="projects", help="Directory to save repositories")
    args = parser.parse_args()
    
    agent = SimpleGitHubAgent(download_dir=args.dir)
    
    print("GitHub Agent ready! (Type 'exit' to quit)")
    while True:
        query = input("\n> ")
        if query.lower() in ("exit", "quit"):
            break
        
        response = agent.process_query(query)
        print(response)

if __name__ == "__main__":
    main()