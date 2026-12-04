import os

from shell_builtins import say,path,go,info,osinfo
def main():
    print("===============================")
    print("      BIENVENUE DANS OPSH")
    print("===============================")
    while True:
        try:
            command = input("opsh> ")
        except KeyboardInterrupt:
            print("\nUtilisez 'quit' pour quitter OPSH.")
            continue
        except EOFError:
            print("\nAu revoir !")
            break  

        if command == "quit":
            print("Au revoir !")  
        elif command=="": 
            continue
        elif command.startswith("say "):
            message = command[4:]
            say(message)
        elif command == "path":
            path()
        elif command.startswith("go "):
            directory = command[3:]
            go(directory)
        elif command == "info":
            info()
        elif command == "osinfo":
            osinfo()
        else:
            print("commande inconnue : " + command)
if __name__=="__main__":
    main()