{
 "cells": [
  {
   "cell_type": "code",
   "execution_count": null,
   "id": "613afcc0-6d73-4189-8bd1-693b1da2502f",
   "metadata": {},
   "outputs": [],
   "source": [
    "#\n",
    "# QCentroid entrypoint\n",
    "# \n",
    "# DO NOT change the name of this file.\n",
    "# DO NOT edit the signature of the run() function.\n",
    "#\n",
    "#\n",
    "# TODO: Import here any non-standard packages you need or your custom modules\n",
    "#\n",
    "\n",
    "\n",
    "# Configure the QCentroid logging feature to see log traces in the dashboard\n",
    "import logging\n",
    "logger = logging.getLogger(\"qcentroid-user-log\")\n",
    "\n",
    "\n",
    "def run(input_data:dict, solver_params:dict, extra_arguments:dict) -> dict:\n",
    "\n",
    "    logger.info(\"Start of my solver...\")\n",
    "\n",
    "    #\n",
    "    # Add your solver's code here, or call it from here if it is already implemented in another module\n",
    "    #\n",
    "\n",
    "    output = {\"message\": \"Hello world!\"}\n",
    "\n",
    "    logger.info(\"End of my solver, returning output.\")\n",
    "\n",
    "    # And this is the output it returns. This output must be a dictionary.\n",
    "    return output"
   ]
  }
 ],
 "metadata": {
  "kernelspec": {
   "display_name": "Python 3 (ipykernel)",
   "language": "python",
   "name": "python3"
  },
  "language_info": {
   "codemirror_mode": {
    "name": "ipython",
    "version": 3
   },
   "file_extension": ".py",
   "mimetype": "text/x-python",
   "name": "python",
   "nbconvert_exporter": "python",
   "pygments_lexer": "ipython3",
   "version": "3.13.5"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 5
}
