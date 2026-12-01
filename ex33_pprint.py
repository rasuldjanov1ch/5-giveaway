#Jupyter_Lab Terminal


from pprint import pprint
import ex33
#__dict__
#__dict__ is literally a dictionary that contains everything in the module. We'll find this __dict__ and many other secret variables all over Python. The contents of __dict__ contains quite a few things that aren't our code, but that's simply things Python needs to work with the module.


print(ex33.__dict__)


#The pprint function is a "pretty printer" that will print the __dict__ in a better format.


pprint(vars(ex33))

#print(ex33.__dict__)
#pprint(vars(ex33))

# print("height is", ex33.height)
# print("height is also", ex33.__dict__['height'])

#Changing the __dict__
#print(f"I am currently {ex33.height} inches tall.")

#ex33.__dict__['height'] = 1000
#print(f"I am now {ex33.height} inches tall.")

#ex33.height = 12
#print(f"Oops, now I'm {ex33.__dict__['height']} inches tall.")


#Reloading module after modification

#If we change the file and need to reload running import again won't work. That's because Python "caches" modules to make them faster. To reload we need to use the import.reload function like this:
#from importlib import reload
#reload(ex33)

#print(pprint.__doc__)
#help(pprint)

